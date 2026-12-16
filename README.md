# apw 🐍

Mina grejer från Advanced Python Workshops (LINC-STEM, hösten 2026). En mapp per workshop.

- `apw2/` – workshop 2: trading strategies ✅
- `apw3/` – workshop 3: Monte Carlo ✅
- `apw4/` – kommer sen
- `slutprojekt/` – algo trading hackathon (slutprojekt, se `slutprojekt/README.md`)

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

Slumpa massor av gånger och ta medelvärdet. Testade på tre grejer:

- **π:** fick 3,138
- **Köpoption:** fick 7,12, Black–Scholes säger 7,13
- **Partikelfilter:** nästan samma som Kalmanfiltret (RMSE-skillnad 0,026)

## Volatilitetsfilter i slutprojektet

1. Räkna volatiliteten med `rolling_std(20)` på prisförändringarna.
2. Dela signalen med volatiliteten, så att vilda tillgångar får mindre position.
3. Om volatiliteten över 20 dagar är mer än dubbelt så hög som över 250 dagar sätts
   positionen till 0.
