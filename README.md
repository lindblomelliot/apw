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

## Plan: volatilitetsfilter i slutprojektet

I slutprojektet ska man bygga en strategi för 15 anonyma tillgångar (A01–A15), och den
rankas på Sharpe **efter handelskostnader** på en dold period. Volatiliteten spelar roll
på två sätt:

1. `evaluation.py` räknar avkastning som prisförändring × antal enheter. En tillgång
   som svänger mycket tar alltså över hela portföljen om man håller lika många enheter i
   allt.
2. Handelskostnaden är antal handlade enheter × volatiliteten. Det kostar alltså mest att
   handla när det svänger mycket.

### Hur jag tänker använda filtret

**Steg 1: skatta volatiliteten.** Volatiliteten syns inte direkt, man ser bara
dagsavkastningarna. Det är samma upplägg som partikelfiltret i workshop 3:

- dolt tillstånd: log-volatiliteten, `h_t = μ + φ·(h_{t-1} − μ) + v_t` (samma typ av
  AR(1)-process som i notebooken)
- mätning: dagens prisförändring, `r_t = exp(h_t / 2) · ε_t`

Partikelfiltret ger en skattning av volatiliteten för varje dag och tillgång. Den borde reagera
snabbare än ett rullande fönster och hoppa mindre än standardavvikelsen över 20 dagar.
Som facit, ungefär som Kalman i workshop 3, jämför jag med en vanlig `rolling_std` och en
EWMA. Om partikelfiltret inte slår dem på validation kör jag på den enklare.

**Steg 2: storleken på positionerna.** Signalen (t.ex. trend, som funkade bäst i
workshop 2) delas med den skattade volatiliteten:

```
position = signal / volatilitet
```

Då tar varje tillgång ungefär lika mycket risk per dag.

**Steg 3: själva filtret.** Jag jämför kortsiktig volatilitet med långsiktig (t.ex. 20
dagar mot 250). När kvoten är hög, alltså när det är oroligt, skalas positionen ner, och
över en gräns går den till noll. Det är då det kostar mest att handla och då trenderna
oftast bryts.

**Steg 4: inte handla för mycket.** Skattningen ändras lite varje dag, och varje litet
hopp blir en trade som kostar. Därför jämnar jag ut volatiliteten (t.ex. EWMA på
skattningen) och ändrar bara positionen när den skiljer sig mer än typ 10 % från
nuvarande.

### Regler att hålla koll på

- Använd bara data fram till dag t. Filtret går framåt i tiden en dag i taget, så det
  tittar inte in i framtiden, men aldrig `shift(-n)`.
- Positionen handlas först dag t+2. Kolla `sharpe_1d_lag` i `evaluation.py`, för om den
  är mycket sämre än `sharpe` hänger strategin på timing den inte har.
- Kolla `sharpe_ex_slippage` mot `sharpe`. Är skillnaden stor handlar filtret för mycket.
- Välj få parametrar (fönster, gräns) och välj en hel platå som funkar, inte den bästa
  enskilda rutan. Det lärde jag mig i workshop 2.

### När det kan gå fel

- Om volatiliteten plötsligt hoppar upp (krasch) ligger filtret efter några dagar, och
  med två dagars fördröjning hinner man tappa innan positionen minskas.
- Om det är lugnt länge blir den skattade volatiliteten väldigt låg, och då blir
  positionerna jättestora. Det behövs ett golv på volatiliteten.
- Om de bästa trenderna kommer just när det är oroligt kan filtret skära bort vinsten.
