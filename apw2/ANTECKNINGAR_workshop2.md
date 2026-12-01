# Workshop 2: Trading strategies (tis 1 dec 2026, 18.15, EC3:210)

## Vad som kom upp i Canvas (30 nov)
- **Meddelande från Elias:** materialet ligger som zip-fil (`apw2.zip`) och ska laddas ner före passet.
- **Närvaro räknas** från och med den här workshoppen.
- **Inlämning efter varje workshop** från och med nu. För certifikatet ska du lämna in **minst 2 av de 3 återstående** workshopparna.
- **Uppgift:** *Workshop 2 – GitHub repo link*, 1 poäng, deadline **tis 1 dec 23:59**.
  1. Kopiera URL:en till din repo på github.com.
  2. Repon måste vara **publik**, eller så måste Elias vara tillagd som collaborator.
  3. Välj *Submit Assignment* → *Website URL*, klistra in länken och skicka.
  4. Skriv en kort sammanfattning av ditt arbete, antingen i inlämningen eller i repon.
  Meddelandet säger att uppgiften gäller Git/GitHub-workshoppen. Själva uppgiften säger däremot "today's workshop", så det är otydligt vilken repo som avses. Det säkraste är att lägga dagens notebook i repon, länka den och skriva en sammanfattning.
- **Modul "Workshop2":** innehåller `apw2.zip` och uppgiften ovan.

## Filer i den här mappen (från apw2.zip)
| Fil | Vad den är |
|---|---|
| `trading.ipynb` | Själva övningen med fyra `#todo`-delar som du skriver själv |
| `evaluation.py` | Färdig utvärdering: `calc_key_figures` (Sharpe, adjusted Sharpe, holding, bias m.m.) och `plot_key_figures` (dashboard) |
| `example_prices.csv` | Dagliga priser 2000–2023 för fem påhittade tillgångar: diamonds, butter, cars, cucumber, bananas |
| `setup.sh`, `README_workshop.md` | Kursens installationsinstruktioner. **Du behöver inte köra `setup.sh`**: kursens `.venv` har redan alla paket (polars, pyarrow och jinja2 lades till) |

Kör notebooken med tolken `.venv` (Python 3.12). Jag har satt VS Code-inställningen `jupyter.notebookFileRoot` till `${fileDirname}`, så att `example_prices.csv` och `evaluation.py` hittas när notebooken körs.

## Vad notebooken går ut på
1. Strategin skrivs som en **funktion av sina parametrar**, och den returnerar positioner (DataFrame: datum × tillgång).
2. Man gör en **sweep** över parametrarna och visar adjusted Sharpe som en heatmap.
3. Parametrarna väljs på **träningsdata (2000–2014)** och utvärderas på **testdata (2015–2023)**.
4. Man letar efter gröna **platåer**, inte enstaka gröna celler.
5. Man **kombinerar topp 5** istället för att satsa allt på en enda parameter.

Viktigt från `evaluation.py`: en position daterad *t* handlas på stängningskursen *t+2*. Slippage är 0,02 dagliga standardavvikelser per handlad enhet. Om `sharpe_1d_lag` är mycket lägre än `sharpe` tyder det på look-ahead bias.

## Att göra under/efter passet
- [ ] `mean_reversion(lookback, smooth)`: positionen ska vara *motsatt* den senaste rörelsen (använd t.ex. `norm_ret`).
- [ ] `trend(lookback, smooth)`: samma idé men med *samma* tecken som rörelsen.
- [ ] `pairs_trade(pair, window)`: om spreaden mellan två korrelerade tillgångar avviker från sitt "normala" läge, satsa på att den går tillbaka.
- [ ] Sista resultatcellen använder `pos_trend`, `best_trend`, `pair_trend`, `best_pair` och `pos_pair`, men **ingen av dem definieras i notebooken**. Du måste själv lägga till celler som väljer topp 5 från sweepen, till exempel med `grid.stack().nlargest(5)` och `combine([...])`. Observera också att funktionen heter `pairs_trade` men anropas som `pair_trend`. Fråga gärna Elias om det här.
- [ ] Lägg notebooken i en publik GitHub-repo och skriv en kort sammanfattning.
- [ ] Lämna in länken i Canvas senast 23:59.

## Testkörning (1 dec)
Alla celler fram till den första `#todo` körs utan fel i `.venv`. Cellerna med `#todo` ger fel tills de är ifyllda, och det är förväntat.
