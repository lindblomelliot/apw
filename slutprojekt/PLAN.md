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
