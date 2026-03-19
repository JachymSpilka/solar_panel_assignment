# Analýza fyzikálních dat – výkon solárního panelu

Tento repozitář obsahuje dvě řešení stejného zadání nad stejným datasetem:

- `pandas_solution.py`
- `polars_solution.py`
- `dataset.csv`

Zadání jsem řešil nad daty o měření výkonu malých solárních panelů. Cílem bylo data vyčistit, spočítat nové veličiny a odpovědět na fyzikální otázky. Zadání je popsáno v přiložených PDF souborech. fileciteturn0file0 fileciteturn0file1

## 1. Postup řešení

### Načtení a první kontrola
Nejdřív jsem si data načetl a zkontroloval:
- prvních 5 řádků
- datové typy
- počet řádků a sloupců

Původní dataset měl **330 řádků a 15 sloupců**.

### Co bylo problematické
Hned na začátku bylo vidět několik problémů:
- čísla byla uložená jako text (`lamp_distance_cm`, `temperature_c`, `voltage_v`, `current_a`)
- ve sloupci `lamp_distance_cm` byly hodnoty jako `"100 cm"` nebo `"50cm"`
- v textových kategoriích byly mezery a překlepy:
  - `Roof ` místo `Roof`
  - `lab-1` místo `Lab-1`
  - `suny` místo `sunny`
  - `indoor lamp` místo `indoor-lamp`
  - `SP_201` místo `SP-201`
- byly tam chybějící hodnoty
- byly tam duplicity
- byly tam nesmyslné fyzikální hodnoty:
  - záporná vzdálenost lampy
  - úhel větší než 90°
  - záporný lux
  - záporný výkon
  - extrémní teplota 82 °C a -18 °C
  - podezřelé extrémy jako lux 250000 nebo 310000

### Čištění dat
Postup čištění byl tento:
1. ořezání mezer a sjednocení textových hodnot
2. převod sloupců na správné datové typy
3. převod `timestamp` na datum a čas
4. označení nesmyslných hodnot jako chybějících (`NaN` / `null`)
5. odstranění přesných duplicit
6. doplnění chybějících číselných hodnot mediánem:
   - nejdřív v rámci stejné kombinace `room + weather`
   - potom globálním mediánem
7. doplnění některých chybějících kategorií jednoduchým pravidlem:
   - `Lab-*` -> `indoor-lamp`
   - `Roof` -> `outdoor-unknown`

Po vyčištění zůstalo **323 řádků**.

## 2. Odpovědi na otázky ze zadání

### Úloha 1 – Které sloupce vypadají problematicky?
Nejproblematičtější byly:
- `lamp_distance_cm`
- `temperature_c`
- `voltage_v`
- `current_a`
- `timestamp`
- `room`
- `weather`
- `panel_id`

Důvod: špatné typy, překlepy, mezery, chybějící hodnoty a nesmyslné fyzikální hodnoty.

### Úloha 2 – Jaké typy chyb jsem našel?
Našel jsem:
- chybné datové typy
- chybějící hodnoty
- duplicity
- překlepy a nekonzistentní text
- záporné nebo fyzikálně nesmyslné hodnoty
- extrémní outliery

### Úloha 3 – Jsou `power_calc` a `power_w` stejné?
Vytvořil jsem:
- `power_calc = voltage_v * current_a`

Hodnoty nejsou úplně stejné. Ve většině řádků jsou si blízké, ale u některých měření je rozdíl výrazný.

Průměrná absolutní odchylka vyšla přibližně **0.12 W**.

Možné důvody:
- zaokrouhlování
- chyba měření
- chyba zápisu
- u několika řádků pravděpodobně špatně zadaný výkon nebo napětí

### Úloha 4 – Jak úhel ovlivňuje výkon?
Průměrný výkon byl nejvyšší zhruba při **15° až 20°** a pak většinou s rostoucím úhlem klesal.

To **částečně dává fyzikální smysl**, protože při menším odklonu dopadá na panel více světla. Výsledek ale není dokonale hladký, protože dataset obsahuje měření z různých podmínek, různých panelů a také šum měření.

### Úloha 5 – Jak silná je závislost lux vs. výkon?
Korelace `light_intensity_lux` vs. `power_w` vyšla přibližně **0.86**.

To znamená:
- závislost je **silná a kladná**
- čím větší intenzita světla, tím větší výkon

Není ale úplně dokonale lineární, protože do hry vstupuje:
- úhel panelu
- typ panelu
- prostředí
- teplota
- šum měření

### Úloha 6 – Kde panel funguje lépe a proč?
Podle průměrného výkonu vychází nejlépe:
1. `sunny`
2. `partly-cloudy`
3. `cloudy`
4. `indoor-lamp`

To dává smysl, protože venkovní sluneční světlo má mnohem vyšší intenzitu než umělé osvětlení v učebně.

### Úloha 7 – Jaké jsou nejlepší podmínky?
Nejvyšší výkon se objevil typicky při kombinaci:
- počasí `sunny`
- vysoký lux
- panel často `SP-301`
- úhel zhruba **15° až 25°**

Jak bych optimalizoval experiment:
- měřit každou kombinaci vícekrát
- oddělit indoor a outdoor experiment
- držet stejný panel a měnit vždy jen jednu veličinu
- přidat kontrolu správného zápisu dat už při měření
- jasněji definovat, co znamenají kategorie prostředí

### Úloha 8 – Jsou anomálie chyby, nebo zajímavý jev?
Našel jsem dva typy anomálií:
- **zjevné chyby**:
  - záporný výkon
  - záporný lux
  - úhel > 90°
  - záporná vzdálenost
  - extrémně vysoký lux
- **možná reálné, ale podezřelé hodnoty**:
  - velmi vysoký výkon při silném slunci

Většina extrémů v tomto datasetu spíš vypadá jako chyba měření nebo zápisu než jako zajímavý fyzikální jev.

### Úloha 9 – Vlastní analýza
Moje vlastní otázka byla:

**Který panel je nejefektivnější vzhledem k intenzitě světla?**

Použil jsem:
- vytvoření nového sloupce `efficiency_per_klux`
- `groupby(panel_id)` / `group_by("panel_id")`
- výpočet průměru

Výsledek:
- nejlépe vyšel **SP-301**
- potom **SP-102**
- ostatní panely měly nižší průměrný výkon na 1000 lux

## 3. Stručné porovnání pandas vs polars

### Pandas
Co mi přišlo lepší:
- je jednodušší na začátek
- je hodně rozšířený
- syntaxe je pro začátečníka přirozenější

Co mi přišlo horší:
- u delšího čištění je kód někdy méně přehledný
- při větších datech bývá pomalejší

### Polars
Co mi přišlo lepší:
- pipeline styl je velmi přehledný
- práce přes `pl.col()` nutí psát systematičtěji
- bývá rychlejší a modernější

Co mi přišlo horší:
- začátek je těžší
- člověk si musí zvyknout na jinou logiku než v pandas
- některé operace jsem musel víc promyslet

## 4. Závěr
Obě řešení dělají stejnou věc:
- načtou data
- vyčistí je
- vytvoří nové veličiny
- spočítají hlavní analýzy
- odpoví na otázky ze zadání

Rozdíl je hlavně ve stylu:
- pandas je víc „klasický“
- polars je víc „pipeline / expression“ přístup
