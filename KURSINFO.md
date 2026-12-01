# apw – Advanced Python Workshops, LINC-STEM (HT 2026)

Fortsättningskurs i Python ("Advanced Python Workshops") som LINC-STEM ger.
Canvas: https://canvas.education.lu.se/courses/44571

## Om kursen
- **Längd:** 5 veckor, 24 nov – 29 dec 2026. Kursen är gratis och öppen för alla LU-studenter.
- **Format:** 4 interaktiva workshops på plats, läsmaterial och ett slutprojekt.
- **Certifikat:** du får ett intyg som går att dela på LinkedIn om du gör klart slutprojektet.
- **Lärare:** Elias Asp. Canvas listar Jens Forssbaeck som lärare.
- **Språk:** engelska.
- **Frågor:** ställs i kursens Discussions på Canvas.
- **Tips från kursen:** gör alla övningar och använd ChatGPT som lärare, inte för att lösa allt åt dig.

## Schema (preliminärt)
Alla pass är tisdagar 18.00–20.00, med akademisk kvart, i **EC3:210** i Holger Crafoords Ekonomicentrum (LUSEM).

| Datum | Ämne | Mapp |
|---|---|---|
| tis 24 nov | Allmän info + Git/GitHub (apw1: skapa den här repon) | – |
| tis 1 dec | Trading strategies | `apw2/` |
| tis 8 dec | Machine Learning eller Monte Carlo + Risk | `apw3/` |
| tis 15 dec | Machine Learning eller Monte Carlo + Risk? | `apw4/` |
| t.o.m. 29 dec | Slutprojekt (för certifikat) | `slutprojekt/` |

## Uppdatering 1 dec 2026
- Workshop 2 (tis 1 dec) handlar om **trading strategies**, inte Machine Learning som det preliminära schemat sa. Materialet (`apw2.zip`) ligger i `apw2/`. Ordningen för de två sista passen är inte bekräftad än.
- **Närvaro räknas** från och med workshop 2.
- **Inlämning efter varje workshop.** För certifikatet ska du lämna in minst 2 av de 3 återstående workshopparna.
- Uppgiften *Workshop 2 – GitHub repo link* ska in senast **tis 1 dec 23:59**. Länka till en **publik** GitHub-repo och skriv en kort sammanfattning av ditt arbete.
- Mer finns i `apw2/ANTECKNINGAR_workshop2.md`.

## Status i Canvas (skannat 24 nov 2026)
- Kursen har inga moduler, uppgifter, sidor eller meddelanden än. Materialet läggs troligen upp vartefter.
- Det finns två diskussionstrådar:
  - *Finding partners for the project*, för att hitta projektpartner.
  - *Questions about the exercises or the course in general.*
- Kursens flikar är Home, Assignments, People, Discussions, Grades, Canvas Survey och Notebook.

## Python-miljö
Kursmappen har en egen virtuell miljö i `.venv/` med Python 3.12. Paketen står i `requirements.txt`: numpy, pandas, matplotlib, scipy, scikit-learn, yfinance, jupyter, plus polars, pyarrow och jinja2 (de tre sista behövs för workshop 2).

```bash
cd ~/Desktop/python-continuation
source .venv/bin/activate      # aktivera miljön (skriv `deactivate` för att lämna den)
pip install -r requirements.txt  # om du behöver installera om paketen
jupyter notebook                 # starta Jupyter
```
I VS Code väljer du tolken `.venv/bin/python` via *Python: Select Interpreter*.

## Mappstruktur
Samma upplägg som Elias zip-filer: en mapp per workshop.
```
apw/                 ← github.com/lindblomelliot/apw (lokalt: ~/Desktop/python-continuation)
├── README.md        ← sammanfattning av vad jag gjort
├── KURSINFO.md      ← den här filen
├── requirements.txt
├── apw2/            ← workshop 2: trading strategies
├── apw3/, apw4/     ← kommande workshoppar
└── slutprojekt/
```
