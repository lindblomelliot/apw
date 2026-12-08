# apw 🐍

Mina grejer från Advanced Python Workshops (LINC-STEM, hösten 2026). En mapp per workshop.

- `apw2/` – workshop 2: trading strategies ✅
- `apw3/` – workshop 3: Monte Carlo ✅
- `apw4/` – kommer sen
- `slutprojekt/` – algo trading hackathon (deadline 29 dec)

## Workshop 2 – trading strategies

Vi fick priser för fem påhittade grejer (diamonds, butter, cars, cucumber och bananas
lol) från 2000 till 2023 och skulle hitta på strategier för att tjäna pengar på dem.
Grejen var att man väljer inställningar på 2000–2014 och sen kollar om det funkar på
2015–2023, alltså data strategin aldrig sett. Annars fuskar man typ.

### Vad jag gjorde

**Mean reversion** – går nåt upp så satsar man på att det går ner igen. Funkade
inte alls, nästan allt blev rött (sämst −1,37). Så den här datan studsar inte tillbaka.

**Trend** – samma sak fast tvärtom, man hänger på rörelsen. Det här funkade! Med
lookback 20–100 dagar blev det grönt både på train och test. Bästa: lookback 50,
smooth 10 → 0,82 på train och 0,81 på test.

**Pairs trading** – man tar två grejer som brukar röra sig ihop och tradar på
skillnaden mellan dem. Funkade sådär. Bra på train men tappade mycket på test.

Sen tog jag topp 5 inställningar för varje strategi istället för att bara köra på
den bästa, och slog ihop trend och pairs.

### Resultat (adjusted Sharpe, högre = bättre)

| Strategi | Train | Test |
|---|---|---|
| Trend, bästa | 0,82 | 0,81 |
| Trend, topp 5 | 0,79 | 0,83 |
| Pairs, bästa | 0,58 | 0,34 |
| Pairs, topp 5 | 0,82 | 0,41 |
| Alla ihop | 0,92 | 0,80 |

### Vad jag fattade

- En enskild grön ruta kan vara ren tur. Pairs såg bra ut på train men föll ihop på
  test. Trend höll för att det var en hel grön *platå*, inte bara en ruta.
- Hade en bugg i pairs där `.cumsum()` hamnade på fel ställe. Pairs blev sämre när jag
  fixade den, men nu stämmer det iaf 😅
- Det spelar ingen roll om man tar `sum` eller `mean` på signalen (skalar bara om
  positionerna). Däremot gör `sign`, att dela med volatiliteten och vilken signal man
  väljer stor skillnad.

## Workshop 3 – Monte Carlo

Grundidén: vill man veta ett väntevärde kan man slumpa massor av gånger och ta
medelvärdet. Felet krymper som 1/√n, så 100 gånger fler dragningar ger 10 gånger
mindre fel.

### Vad jag gjorde

**Skatta π** – slumpa 100 000 punkter i en kvadrat och räkna hur många som hamnar
innanför kvartscirkeln. Fick 3,138, alltså nära men inte exakt.

**Prissätta en köpoption** – simulerade 100 000 slutkurser för en aktie (geometrisk
brownsk rörelse) och tog medelvärdet av utdelningen. Fick 7,12, och Black–Scholes-formeln
ger 7,13. Så Monte Carlo landar rätt även när det inte finns en formel att kolla mot.

**Partikelfilter** – ett dolt tillstånd som man bara ser genom brusiga mätningar. 1000
partiklar gissar var tillståndet är, får vikt efter hur bra de stämmer med mätningen och
dras sen om (resampling). Kalmanfiltret räknar ut exakt svar här, så det fick vara facit:

| | RMSE |
|---|---|
| Partikelfilter mot sant tillstånd | 0,483 |
| Kalmanfilter mot sant tillstånd | 0,470 |
| Partikelfilter mot Kalmanfilter | 0,026 |

Partikelfiltret hamnar nästan exakt på Kalman. Resten av felet är mätbruset, och det går
inte att få bort hur bra filtret än är.

## Volatilitetsfilter i slutprojektet

Så här tänker jag implementera volatilitetsfiltret i `my_strategy()` i
`slutprojekt/strategy.py`:

1. Räkna dagliga prisförändringar för varje tillgång med `diff()`.
2. Skatta volatiliteten med en rullande standardavvikelse, t.ex. över 20 dagar
   (`rolling_std(20)`). Det använder bara gammal data, så det tittar inte in i framtiden.
3. Dela signalen (t.ex. trend från workshop 2) med volatiliteten, så att tillgångar som
   svänger mycket får mindre position: `position = signal / volatilitet`.
4. Själva filtret: jämför kort volatilitet (20 dagar) med lång (250 dagar). Om den korta är
   mer än typ dubbelt så hög sätts positionen till 0, eftersom det då är för oroligt.

```python
vol_kort = pl.col(a).diff().rolling_std(20)
vol_lang = pl.col(a).diff().rolling_std(250)
signal = pl.col(a) / pl.col(a).shift(50) - 1                # enkel trend
position = (signal / vol_kort).fill_null(0)
position = pl.when(vol_kort > 2 * vol_lang).then(0).otherwise(position)
```

Senare kan man byta den rullande standardavvikelsen mot ett partikelfilter som i
workshop 3, där volatiliteten är det dolda tillståndet.
