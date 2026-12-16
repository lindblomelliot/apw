# Slutprojekt – plan

## Uppgiften (från Canvas, hämtat 16 dec)
- Strategi för 15 anonyma tillgångar (A01–A15). Elias kör den på hemlig framtida data, **högst Sharpe vinner**.
- Position dag t handlas dag t+2, ingen look-ahead. Handelskostnader räknas med.
- Lämna in: länk till repo med `strategy.py`, det den behöver och `README.md` (idé, hur testat, när den kan faila). **Inga datafiler i repon** (redan i `.gitignore`).
- Namnge alla i gruppen. Deadline **29 dec**.

## Första test (snabba baslinjer)
Train = 2015–2022, validering = 2023 (bara ett år, så brusigt).

| Strategi | Sharpe train | Sharpe val |
|---|---|---|
| Bara long, lika risk | 0,38 | 0,60 |
| Trend snabb (8/32) | 0,66 | 0,45 |
| Trend mellan (16/64) | 0,71 | 0,05 |
| Trend långsam (32/128) | 0,61 | −0,44 |
| Mean reversion 5/20 d | ≈ −1 | ≈ −0,7 |

Trend funkar på train, mean reversion inte alls (samma som i workshop 2).

## Idé
1. **Trend som grund:** blanda flera hastigheter (snabb + mellan) i stället för att välja en, mindre risk att overfitta.
2. **Vol-skalning:** positionen i enheter = signal / volatilitet, så alla tillgångar bidrar lika mycket risk.
3. **Lite long-bias:** long-only gav positiv Sharpe båda perioderna, kanske blanda in en liten bit.
4. **Volatilitetsfiltret** från workshop 3 (position 0 när kort vol > 2 × lång vol).
5. **Mindre handel:** avrunda/trögare positioner så kostnaden inte äter upp allt.

Välj inställningar på train, kolla på val **en gång** på slutet.

## Test 2: 12 signaler + ExtraTrees (16 dec)
12 signaler i `signals.py`, testade i `test_signals.py`. ML körs walk-forward (tränas om var 63:e dag, bara på det som var känt då), så det är ärligt.

| | Sharpe 2017–22 | Sharpe 2023 |
|---|---|---|
| Bästa enskilda (ma200, breakout, rsi) | ≈ 0,9 | −0,7 till 0,3 |
| **Medel av 11 signaler** | **1,01** | 0,02 |
| ExtraTrees (regression) | 0,4–0,7 | −0,1 till 0,3 |
| ExtraTrees (upp/ned-klassare, 20 d) | 0,73 | 0,57 |
| Ridge | 0,15 | −0,3 |

- ExtraTrees slår **inte** medelvärdet. Klassaren ser bra ut 2023 men är nästan 100 % long, alltså mest "köp och håll" (som också gav 0,58 2023).
- 2023 är bara ett år och gick dåligt för trend överlag, så det säger inte så mycket.
- `strategy.py` kör nu medelvärdet: 0,82 på hela train, 0,02 på val.

## Att fundera på
- Hemliga datan: får strategin historik före perioden? Annars blir de första ~100–250 dagarna noll. Fråga Elias.
- Testa long-bias-vikt, vol-filtret och smoothing mot kostnad.

## Ingen historik på hemliga datan (Elias, 16 dec)
- **Kritiskt:** körd på bara 2023 (250 dagar) tar strategin **0 positioner**. `mom_250_skip20` och `ma200_dist` hinner aldrig få värden, och NaN i en signal nollar hela medelvärdet. `_norm` behöver 100 dagar, och trend är NaN fram till ungefär dag 119.
- Måste fixas: medel av de signaler som finns, kortare fönster och normalisering som funkar från start.
- **Fixat:** fasta skalor (skattade en gång på train), `min_periods=10`, momentum använder den historik som finns, och `strategy.py` tar medel av de signaler som har värden. Positioner från dag 10.
- `test_no_history.py` kör ett år i taget utan historik, som på den hemliga datan. Snitt 2016–22: **0,88** utan historik, 0,75 med, benchmark 0,71. 2023: −0,36 (benchmark 0,17).
- **Hädanefter testar vi så här**, inte med full historik.

## Test 3: long-bias, vol-filter, mindre handel (16 dec)
`test_tweaks.py`, bara train (2016–22 + två halvor).
- Handelskostnad kostar bara ~0,05 Sharpe → smoothing/buffer gör det sämre. Struntar i det.
- Long-bias hjälper 2016–19 men skadar 2020–22, behåller bara 1/11.
- Mjukt vol-filter (skala med lång vol / kort vol, max 1) var bättre i båda halvorna (0,88 → 0,93), inlagt i `strategy.py`.
- Val 2023: 0,02 → −0,05. Brus åt andra hållet, ett år säger inte mycket.

## Test 4: signaler från open/high/low/volume (16 dec)
Allt hittills använder bara close. `test_ohlcv.py` testar 7 OHLCV-signaler (clv, intraday-/overnight-momentum, donchian på high/low, OBV, volymviktad momentum, reversal efter volymspik) och range-vol för sizing.
- För sig: bäst donchian 0,75, OBV 0,61, overnight 0,60, men de är mest trend i ny form (korr 0,5–0,8 med nuvarande).
- Inlagda i medelvärdet (utan historik, 2016–22): allt inom ±0,06 av 0,88. Bästa är *omvända* trendsignaler, alltså bara utspädning, inget nytt. Range-vol sizing: 0,85, sämre.
- **Inte värt det:** `my_strategy` får bara close (Elias mall), så OHLCV skulle kräva att han ändrar sin körning. Kör vidare på close.

## Test 5: candle-/volymmönster (16 dec)
`test_patterns.py`, 11 mönster från listan som dagliga varianter (ORB/VWAP/session-saker går inte med dagsdata). Bara train.
- Breakout-/momentum-mönstren (prior high/low, volume breakout, c2c) ≈ 0,5 för sig men är trend igen (korr 0,3–0,7).
- Reversal-mönstren (fakeout, S/R pullback, climax reversal) **förlorar** ≈ −0,4 till −0,6: trenden fortsätter i stället.
- Gap and go, ORB, close location, VWAP ≈ 0, och dör av 2 dagars fördröjning.
- Enda intressanta: **OH/OL** 0,45, nästan okorrelerad (0,09). Men skör: ≈ 0,2–0,4 över andra parametrar, per år −1,5 till +1,4. Inblandad i strategin: max +0,02 och sämre 2020–22. Inte med.

## Test 6: vikter och storlek (16 dec)
`test_sizing.py`, bara train, ett år i taget utan historik (snitt 2016–22 / 16–19 / 20–22). Nuvarande: 0,88 / 1,06 / 0,64.
- **Vol-styrning av portföljen** (skala hela boken med ex ante-risk sqrt(w'Σw), mot sin egen median): 1,10 / 1,27 / 0,86. Realiserad pnl-vol sämre (0,90).
- **Korrelation mellan tillgångar** (pos = D⁻¹ R⁻¹ s, R krympt 50 % mot I): 1,09 / 1,18 / 0,97.
- **Båda ihop: 1,22 / 1,33 / 1,07**, stabilt för krympning 0,5–0,75 och span 60–120. Med full historik 2016–22: 0,87 → 1,01, 1d-lag 0,84 (ingen look-ahead-varning).
- Vikter mellan signaler: lika per grupp 0,92 men 20–22 svagare, 1/risk per signal 0,86. Inte värt det.
- **Inlagt i `strategy.py`** (krympning 0,5, kov-span 60). Utan historik: snitt 2016–22 1,22 (var 0,88), **2023: 0,17** (var −0,36, benchmark 0,17). Med historik 2023: −0,11 (var −0,05).
- Obs: position bias föll 0,5 → 0,2. Korrelationsjusteringen tar bort mycket av den gemensamma long-exponeringen.

## Test 7: fler varianter + stresstest (16 dec)
`test_more.py`, bara train, ett år i taget utan historik. Nuvarande: 1,22 / 1,33 / 1,07.
- Trend-hastigheter: allt 1,16–1,27. Bara långsamma 1,27 men bara bättre 16–19. Ingen ändring.
- Mer momentum mellan tillgångarna: 1,18–1,20, bara det 0,78. Ingen ändring.
- Krympning 0,25/0,75 och long-tilt: 1,05–1,20, tilten gör 2020–22 klart sämre. Ingen ändring.
- **Nuvarande ligger på en platå**, bra tecken.
- Stresstest: halvår utan historik bara 50 % positiva (median 0,38). Max drawdown 1,7 års-std, längst 250 dagar under topp. Dubbel/trippel kostnad: 1,41 → 1,28 / 1,15.
- **Beroende av A11** (Sharpe 1,6 för sig): utan den 0,68, utan någon annan 0,9–1,35. Slumpade 10 av 15: 0,44–1,29.

## Sökning efter missad struktur (16 dec)
Snabb skanning av train (vol-normaliserade dagsavkastningar, std-fel för en korrelation ≈ 0,022):
- Autokorrelation per tillgång och för residualer (marknaden borttagen): ≈ 0 på alla lags. Bara marknaden som helhet har lite positiv lag 1–3 (≈ 0,05). Det är trend, som vi redan har.
- Lead-lag mellan tillgångar (lag 2–5): snitt |korr| 0,02 = brusnivå. Max 0,09 bland 840 par, väntat av slump.
- Veckodag/månad: inget utöver brus. PCA: marknaden förklarar 40 %.
- Trend på hela marknaden som extra del: 0,66–1,19, inte bättre.
- **Slutsats:** ingen annan struktur att hämta, datan ser ut som riktiga marknader. Std-fel på Sharpe över 1 år ≈ 1,0.
