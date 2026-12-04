# Caracterizarea senzorului DHT11 în raport cu predicțiile psihrometrice teoretice

[English](README.md) · Română

Cât de bine respectă legile fizicii un senzor de temperatură și umiditate DHT11 care costă sub 2 USD? Am testat acuratețea acestui senzor DHT11 folosind o placă ESP32 și nimic mai mult decât o cutie de pantofi, puterea soarelui și un strop de data science. La 2 USD, senzorul este destul de precis, deși are un defect despre care vom vorbi mai jos.

<details>
<summary><b>Cuprins</b></summary>

- [TL;DR (pe scurt)](#tldr-pe-scurt)
- [Conținutul repository-ului](#conținutul-repository-ului)
- [Ce este relația psihrometrică?](#ce-este-relația-psihrometrică)
- [Senzorul (DHT11)](#senzorul-dht11)
- [Experimentul (metodologie și echipamente)](#experimentul-metodologie-și-echipamente)
  - [Montajul](#montajul)
  - [Sursa de căldură](#sursa-de-căldură)
  - [Programul](#programul)
  - [Datele](#datele)
  - [Cele trei sesiuni](#cele-trei-sesiuni)
  - [Analiza statistică](#analiza-statistică)
- [Rezultatele](#rezultatele)
  - [Sesiunea 1 (Run 1)](#sesiunea-1-run-1)
  - [Sesiunea 2 (Run 2): sesiunea principală](#sesiunea-2-run-2-sesiunea-principală)
  - [Sesiunea 3 (Run 3): placa și salturile misterioase](#sesiunea-3-run-3-placa-și-salturile-misterioase)
  - [Compararea sesiunilor](#compararea-sesiunilor)
- [Limitări](#limitări)
- [Concluzii](#concluzii)
  - [Direcții viitoare](#direcții-viitoare)
- [Referințe](#referințe)
- [Mențiuni](#mențiuni)

</details>

## TL;DR (pe scurt)

- DHT11 urmărește foarte bine tendința teoretică (R² ≈ 0,95 în Sesiunile 1 și 2), dar **indică sistematic valori prea mari**: reziduul mediu este de +3,38 % UR (Sesiunea 1) și +5,80 % UR (Sesiunea 2), iar limitele de concordanță Bland–Altman sunt integral peste zero.
- Eroarea sistematică (*biasul*) este **proporțională** cu creșterea temperaturii: panta măsurată (−1,49 și −1,99 %/°C) este mai puțin abruptă decât cea teoretică (−2,00 și −2,72 %/°C).
- În jurul valorii de **34–35 °C**, senzorul înregistrează salturi bruște și identice de ±2,9 °C și ∓2,0 % UR, în toate cele trei sesiuni. Acest comportament seamănă cu un prag din tabelul intern de compensare al senzorului, nu cu o perturbație externă.
- Mutarea plăcii ESP32 în afara cutiei nu a eliminat nici eroarea sistematică, nici salturile, deci autoîncălzirea plăcii nu este cauza principală.
- Senzorul nu este potrivit pentru verificarea condițiilor din sălile de operație (ANSI/ASHRAE 170, ±5 % UR): eroarea sistematică și limitele de concordanță consumă practic întreaga toleranță.

## Conținutul repository-ului

```
├── README.md        <-- acest fișier (versiunea în engleză)
├── README.ro.md     <-- versiunea în română
├── data/            <-- fișierele CSV brute pentru cele trei sesiuni
├── images/          <-- imaginile folosite în acest fișier
├── plots/           <-- graficele datelor fiecărui experiment, separate pe limbi
└── scripts/         <-- programul pentru ESP32 și scriptul principal folosit în acest experiment
```

## Ce este relația psihrometrică?

Pe scurt, relația psihrometrică descrie legătura dintre _umiditate_ și _temperatură_.

Aerul conține întotdeauna o anumită cantitate de vapori de apă, dar există o limită a cantității pe care o poate reține, iar această limită depinde foarte mult de temperatură: aerul cald poate reține mult mai mulți vapori decât cel rece. Limita se numește *presiunea de saturație a vaporilor*, $e_{sat}(T)$, și crește exponențial odată cu temperatura (aceasta este relația Clausius–Clapeyron, dedusă riguros în [[3](#ref-3)]). Ceea ce raportează un senzor de umiditate este umiditatea *relativă* (UR): cantitatea de vapori aflată efectiv în aer ($e$), exprimată ca procent din acea limită:

$$
\mathrm{UR} = 100 \cdot \frac{e}{e_{sat}(T)} \quad [\mathrm{Procent}]
$$

Acum imaginați-vă o cutie sigilată. Nu intră și nu iese umezeală, așa că $e$ rămâne constant, dar, pe măsură ce cutia se încălzește, limita $e_{sat}(T)$ crește rapid. Aerul conține exact aceeași cantitate de apă ca înainte, dar ar putea reține mult mai multă, așa că ajunge să fie „mai gol”. Nu există o formulă exactă și simplă pentru $e_{sat}(T)$, astfel că, în practică, valoarea se calculează folosind aproximații empirice. Ecuațiile lui Buck [[2](#ref-2)], formula Magnus în forma îmbunătățită de Alduchov și Eskridge [[1](#ref-1)] și ecuația Tetens, folosită mai jos, sunt metode cunoscute, iar toate se abat cu aproximativ cel mult 0,3 % de la valoarea exactă în intervalul 0–50 °C.

Cu alte cuvinte, pe măsură ce temperatura crește, umiditatea relativă măsurată ar trebui să scadă.

Valoarea teoretică de referință presupune conservarea umidității absolute în camera sigilată. Presiunea de saturație a vaporilor de apă la temperatura *T* (°C) este calculată cu ecuația Tetens [[12](#ref-12)], în forma prezentată de Murray [[11](#ref-11)] (rescrisă aici pentru T exprimată în °C):

$$
e_{sat}(T) = 6.1078 \cdot \exp\left(\frac{17.27\,T}{T + 237.3}\right) \quad [\mathrm{hPa}]
$$

Presupunând că presiunea parțială a vaporilor de apă rămâne constantă în raport cu starea de referință (*T*<sub>ref</sub>, UR<sub>ref</sub>), umiditatea relativă teoretică la temperatura *T* este:

$$
\mathrm{UR}_{teor}(T) = \frac{\mathrm{UR}_{ref}}{100} \cdot \frac{e_{sat}(T_{ref})}{e_{sat}(T)} \cdot 100
$$

Punctul de referință (*T*<sub>ref</sub>, UR<sub>ref</sub>) este mediana primelor 5 citiri din fiecare sesiune. Reziduurile sunt definite astfel: **reziduu = UR<sub>măsurată</sub> − UR<sub>teoretică</sub>**.


## Senzorul (DHT11)

Vedeta experimentului este senzorul DHT11. Este un senzor ieftin de temperatură și umiditate, produs de ASAIR. Datorită prețului redus (în jur de 2 USD), este foarte răspândit în proiectele pasionaților și în aplicațiile didactice, de la IoT și proiecte de case inteligente până la mecatronică. Este cel mai mic și mai ieftin senzor din gama ASAIR (în comparație cu DHT22, care este mai mare și mai performant).

În esență, senzorul are două componente: un senzor capacitiv de umiditate și ceea ce se numește termistor (practic, un rezistor a cărui rezistență electrică se modifică în funcție de temperatură).

[Site-ul Adafruit](https://learn.adafruit.com/dht/overview) descrie DHT11 ca fiind „potrivit pentru o umiditate între 20 și 80 %, cu o acuratețe de 5 %” (în traducere).

Senzorul are 4 pini:
- VCC (3,3 V sau 5 V)
- DATA (ieșire de date pe un singur fir)
- NC (nu se conectează)
- GND (masă)

Pentru ca placa să poată citi corect senzorul, acesta trebuie conectat la un rezistor, pentru a evita scurtcircuitarea (nu mă întrebați de unde știu). Uneori, senzorii DHT11 se găsesc montați pe o plăcuță de dezvoltare (*breakout board*), care simplifică montajul. Aceasta are doar 3 pini (pinul NC lipsește) și un rezistor integrat, deci nu mai este nevoie să conectați unul extern: îl conectați și gata! Acesta este montajul folosit în experiment.

## Experimentul (metodologie și echipamente)

Conceptual, experimentul este foarte simplu: găsim o metodă de a crește treptat temperatura senzorului într-un mediu închis, înregistrăm temperatura și umiditatea, calculăm relația dintre cele două și verificăm dacă se potrivește cu ceea ce ne-am aștepta. Din acest plan rezultă două provocări principale: mai întâi, găsirea unui mediu închis și, apoi, găsirea unei surse constante de căldură, care să poată fi aplicată relativ uniform mediului respectiv. Din fericire, avem o sursă de căldură destul de fiabilă, pe care (unii dintre noi) o vedem în fiecare zi: soarele! Așadar, soluția a fost să sigilez senzorul într-o cutie mică, să o las câteva minute la soare și să văd ce se întâmplă. Destul de simplu, nu?

### Montajul

Senzorul a fost amplasat în două cutii: o cutie mai mică, din plastic, care servea drept mediu sigilat, așezată apoi într-o cutie neagră de carton, pentru a maximiza încălzirea produsă de soare. Nu este un montaj ideal, să fim sinceri, dar este cea mai bună variantă pe care am putut-o realiza cu materialele pe care le aveam la dispoziție atunci.

<p align="center">
  <img src="images/fig0_setup_ro.png" alt="Configuratie Experimentala">
  <i>Figura 0. Configurația experimentală.</i>
</p>

### Sursa de căldură

De ce soarele? În parte pentru că este gratis, dar și pentru că s-a dovedit a fi o sursă de căldură surprinzător de bună pentru acest experiment: nu adaugă umezeală în cutie (o sursă care ar face asta ar compromite întreaga premisă), încălzește treptat, iar pe un cer senin oferă rezultate relativ reproductibile. Cutia neagră de carton îndeplinește două roluri: absoarbe lumina soarelui și protejează cutia de plastic de vânt.

Cealaltă parte a problemei este etanșarea, deoarece întreaga teorie se bazează pe menținerea constantă a cantității de vapori de apă din cutie. Orificiile prin care trec cablurile au fost astupate cu șervețele de hârtie, ceea ce face ca această ipoteză să fie, mai mult sau mai puțin, adevărată. Senzorul a fost susținut de un mic suport, astfel încât să atârne în mijlocul cutiei, fără să atingă pereții.

Dacă vremea nu ține cu voi și vreți să repetați experimentul, orice sursă de căldură „uscată” ar trebui să funcționeze, de exemplu un uscător de păr sau un calorifer, atât timp cât căldura nu deteriorează componentele electronice.

### Programul

Pentru a înregistra toate datele, am folosit placa de dezvoltare ESP32. Este o placă simplă și ușoară, care are tot ce este necesar pentru acest experiment. Un avantaj deosebit este că are Bluetooth și Wi-Fi integrate, precum și memorie flash, ceea ce înseamnă mai puține cabluri și carduri SD de gestionat (în comparație cu un Arduino sau un Raspberry Pi). Am folosit biblioteca `WiFi.h` pentru a crea o interfață web. Accesarea datelor este la fel de simplă ca deschiderea adresei IP a ESP32 în browserul vostru preferat și apăsarea unui buton. Se va descărca apoi un fișier CSV cu toate înregistrările efectuate de la pornirea plăcii și păstrate în memoria acesteia.

### Datele

Placa citește senzorul la fiecare 2 secunde (cel mai scurt interval permis de protocolul de comunicație al DHT11) și păstrează fiecare citire în memoria RAM. Pagina servită pe portul 80 afișează temperatura și umiditatea curente și se reîmprospătează automat la fiecare 5 secunde, iar ruta `/csv` returnează întregul jurnal sub forma unui fișier descărcabil, cu trei coloane: `time_s`, `temperature_c` și `humidity_pct`.

<p align="center">
  <img src="images/fig1_web_ui.png" alt="Interfața web a ESP32">
  <i>Figura 1. Interfața web furnizată de ESP32, accesibilă de pe orice dispozitiv conectat la rețeaua Wi-Fi locală. Afișează temperatura și umiditatea curente, numărul de citiri și un link direct pentru descărcarea fișierului CSV.</i>
</p>

### Cele trei sesiuni

Am efectuat experimentul de trei ori, ajustând montajul după fiecare rulare. În descrierile de mai jos, „date curate” înseamnă intervalul dintr-o rulare în care nu apar salturi și pe care l-am analizat efectiv.

**Sesiunea 1 (Run 1).** Prima încercare. DHT11 și ESP32 au stat împreună în cutia de plastic, pe care am lăsat-o parțial deschisă pentru a scoate cablul USB. Deschiderea a permis aerului din interior să se amestece cu cel de afară, așa că aceasta este sesiunea în care cutia a fost cel mai puțin etanșă. Înregistrarea a durat 5,1 minute de date curate (153 de citiri), la temperaturi cuprinse între 27,7 și 34,9 °C, până când s-a întâmplat ceva brusc: temperatura a scăzut cu 2,9 °C într-un singur interval de eșantionare de 2 secunde.

**Sesiunea 2 (Run 2).** De data aceasta, cutia de plastic (în care se aflau în continuare atât senzorul, cât și placa ESP32) a fost introdusă în cutia neagră de carton, cu toate deschiderile sigilate. Temperatura a crescut treptat de la 23,4 °C la 36,6 °C în aproximativ 32 de minute. La t ≈ 12,3 min, la aproximativ 34,5 °C, a apărut același tip de salt brusc (ΔT = −2,9 °C, ΔUR = +2,0 %). Date curate analizate: 5,5–12,0 min (195 de citiri), 28–35 °C.

**Sesiunea 3 (Run 3).** Pentru a exclude posibilitatea ca ESP32 să încălzească senzorul, am mutat placa în afara cutiei de plastic. În interior a rămas doar DHT11 (împreună cu cablul de date), iar cutia de plastic a fost pusă din nou în cutia de carton. Temperatura a crescut de la 24,8 °C la 35,0 °C în aproximativ 33 de minute, iar salturile au reapărut: trei, la aproximativ 34,5 °C (t ≈ 17,2; 25,4 și 27,9 min), fiecare cu ΔT = ±2,9 °C și ΔUR = ∓2,0 %. Date curate analizate: 2,0–10,0 min (240 de citiri), 25–32 °C.

<p align="center">
  <img src="images/fig2_run3_setup.png" alt="Configurația Sesiunii 3">
  <i>Figura 2. Configurația Sesiunii 3: placa ESP32 se află în afara cutiei de plastic, pentru a elimina influența termică a plăcii asupra senzorului. Cutia de plastic rămâne în interiorul cutiei negre de carton.</i>
</p>

### Analiza statistică

Analiza include:

- o regresie liniară a UR în funcție de temperatură (pantă, ordonată la origine, erori standard, R²), comparând panta empirică cu panta teoretică a modelului psihrometric;
- coeficientul de corelație Pearson (*r*), împreună cu valoarea p asociată;
- RMSE (eroarea medie pătratică) a măsurătorilor față de curba teoretică, exprimată procentual;
- un test t pentru un singur eșantion, aplicat reziduurilor, cu H₀: μ<sub>reziduu</sub> = 0, pentru a verifica existența unei erori sistematice;
- analiza Bland–Altman [[4](#ref-4), [5](#ref-5)] a concordanței dintre experiment și teorie, folosind eroarea sistematică medie (*biasul*) și limitele de concordanță de 95 % (media ± 1,96·SD).


## Rezultatele

Cele trei figuri-sumar de mai jos (Figurile 3, 4 și 5) au aceeași structură. În partea de sus sunt reprezentate temperatura (roșu) și umiditatea (albastru, linie întreruptă) în funcție de timp. În stânga jos este reprezentată umiditatea în funcție de temperatură: citirile senzorului sunt punctele albastre, curba teoretică este verde, iar dreapta de regresie liniară a senzorului este linia întreruptă portocalie. În dreapta jos se află un grafic Bland–Altman, care arată cât de mult se abat valorile senzorului de la teorie (axa verticală), pe întregul interval al valorilor umidității; banda umbrită reprezintă limitele de concordanță de 95 %, adică intervalul în care se încadrează 95 % dintre diferențele dintre senzor și teorie.

În tabele, reziduul este calculat ca umiditatea măsurată minus umiditatea teoretică, deci o valoare pozitivă înseamnă că senzorul indică o umiditate mai mare decât cea prezisă de teorie. R² arată cât de aproape sunt citirile de o dreaptă (valoarea 1 ar însemna o potrivire perfectă), iar RMSE reprezintă mărimea tipică a diferenței față de teorie.

### Sesiunea 1 (Run 1)

Prima rulare mi-a oferit 153 de citiri între 27,7 și 34,9 °C. Temperatura a crescut constant, iar umiditatea relativă a scăzut odată cu ea, exact în direcția prezisă de teorie.

<p align="center">
  <img src="plots/ro/exp1/07_summary_panel.png" alt="Rezultate Sesiune 1">
  <i>Figura 3. Rezultatele Sesiunii 1: evoluția temperaturii și umidității în timp (sus), UR în funcție de temperatură, cu regresie liniară și curbă teoretică (jos stânga), grafic Bland–Altman (jos dreapta).</i>
</p>

| Indicator | Sesiunea 1 | Valoare teoretică / prag |
|---|---|---|
| n citiri | 153 | — |
| Pantă empirică (%/°C) | −1.486 ± 0.027 | −1.997 |
| R² (regresie liniară) | 0.9534 | — |
| Pearson r | −0.9764 (p < 0.001) | — |
| RMSE față de teorie (%) | 3.71 | — |
| Reziduu mediu (%) | +3.38 | 0 |
| SD al reziduurilor (%) | 1.52 | — |
| Test t (H₀: μ = 0) | t = 27.55; p < 0.001 | p < 0.05 → H₀ respinsă |
| Bias Bland–Altman (%) | +3.38 | 0 |
| Limite de concordanță 95 % (%) | [+0.41; +6.36] | — |

*Tabelul 1. Rezultatele statistice ale Sesiunii 1 (n = 153, T = 27,7–34,9 °C).*

Să traducem cifrele acestea în limbaj obișnuit. Un R² de 0,9534 înseamnă că citirile se află foarte aproape de o dreaptă, deci senzorul se comportă consecvent. Problema este că dreapta se află în locul greșit: în medie, DHT11 indică o umiditate cu 3,38 % UR mai mare decât prezice teoria, iar testul t arată că nu este vorba de o simplă întâmplare (p < 0,001). Cu alte cuvinte, în medie, senzorul chiar nu este în concordanță cu teoria. Limitele de concordanță Bland–Altman, [+0,41; +6,36] %, sunt integral pozitive și spun același lucru: senzorul supraestimează sistematic umiditatea. În plus, panta senzorului (−1,486 %/°C) este mai puțin abruptă decât cea teoretică (−1,997 %/°C), diferența fiind de +0,511 %/°C. Altfel spus, eroarea sistematică nu este constantă: crește pe măsură ce cutia se încălzește (este o eroare *proporțională*).

### Sesiunea 2 (Run 2): sesiunea principală

Sesiunea 2 este cel mai curat set de date din întregul studiu și cel în care am cea mai mare încredere. De data aceasta, cutia a fost sigilată corespunzător, așa că încălzirea a fost mai lentă și mai uniformă, iar eu am obținut 195 de citiri curate între 28 și 35 °C.

<p align="center">
  <img src="plots/ro/exp2/07_summary_panel.png" alt="Rezultate Sesiune 2">
  <i>Figura 4. Rezultatele Sesiunii 2. Temperatura crește mai lent și mai uniform decât în Sesiunea 1, ceea ce reflectă izolarea termică mai bună oferită de sistemul cu două cutii. Perturbația de la t ≈ 12,3 min apare sub forma unui salt discontinuu.</i>
</p>

| Indicator | Sesiunea 2 | Valoare teoretică / prag |
|---|---|---|
| n citiri | 195 | — |
| Pantă empirică (%/°C) | −1.986 ± 0.034 | −2.723 |
| R² (regresie liniară) | 0.9460 | — |
| Pearson r | −0.9726 (p < 0.001) | — |
| RMSE față de teorie (%) | 6.10 | — |
| Reziduu mediu (%) | +5.80 | 0 |
| SD al reziduurilor (%) | 1.89 | — |
| Test t (H₀: μ = 0) | t = 42.94; p < 0.001 | p < 0.05 → H₀ respinsă |
| Bias Bland–Altman (%) | +5.80 | 0 |
| Limite de concordanță 95 % (%) | [+2.10; +9.50] | — |

*Tabelul 2. Rezultatele statistice ale Sesiunii 2 (n = 195, T = 28–35 °C).*

Aceeași poveste ca în Sesiunea 1, doar că mai pronunțată: o potrivire foarte bună cu o dreaptă (R² = 0,946), o eroare sistematică medie de +5,80 % UR față de teorie și un test t care respinge ipoteza că „senzorul este în concordanță cu teoria”, cu p < 0,001. Un lucru merită remarcat: limitele de concordanță, [+2,10; +9,50] %, sunt *mai largi* decât în Sesiunea 1 (7,4 față de 6,0 puncte procentuale în total), iar reziduurile sunt și ele mai răspândite (SD de 1,89 față de 1,52 %), deși încălzirea a fost mai lentă și mai uniformă.

### Sesiunea 3 (Run 3): placa și salturile misterioase

Această rulare a avut două obiective: să verific dacă ESP32 încălzea senzorul și să aflu ce provoacă salturile bruște care au apărut în jurul valorii de 34,5 °C în fiecare dintre sesiunile anterioare.

<p align="center">
  <img src="plots/ro/exp3/07_summary_panel.png" alt="Rezultate Sesiune 3">
  <i>Figura 5. Rezultatele Sesiunii 3. Faza curată (0–8 min după trunchiere) are R² = 0,028, valoare explicată de intervalul restrâns de temperatură și de rezoluția de 1 % a senzorului. Cele trei perturbații din faza de echilibru (t > 10 min) apar sub forma unor salturi rectangulare repetate.</i>
</p>

Încălzirea (faza curată din figură) are o potrivire foarte slabă cu o dreaptă, din motivele menționate în descrierea figurii. Partea interesantă urmează după aceea și, sincer, este cel mai important rezultat al întregului experiment. După ce cutia a ajuns la echilibru termic, iar temperatura s-a menținut în jurul valorii de 34–35 °C, un detector automat a identificat trei salturi bruște identice:

| Moment | ΔT | ΔUR | Corecție cumulată aplicată |
|---|---|---|---|
| t = 17.23 min | −2.9 °C | +2.0 % | +2.90 °C / −2.00 % |
| t = 25.43 min | +2.9 °C | −2.0 % | 0.00 °C / 0.00 % |
| t = 27.93 min | −2.9 °C | +2.0 % | +2.90 °C / −2.00 % |

*Tabelul 3. Salturile de calibrare detectate automat în faza de echilibru a Sesiunii 3.*

Uitați-vă cât de regulate sunt: au mereu aceeași amplitudine (±2,9 °C și ±2,0 % UR), ambele canale sar în același moment, în direcții opuse, și se întâmplă mereu la aproximativ aceeași temperatură (34–35 °C), în toate cele trei sesiuni. Comportamentul este mult prea ordonat pentru a fi o perturbație externă și indică în mod clar un **artefact intern de calibrare al senzorului DHT11**. Cea mai bună explicație pe care o pot oferi este că algoritmul intern de compensare al senzorului folosește un tabel discret de calibrare, cu o limită între segmente undeva în jurul valorii de 34–35 °C. Când temperatura oscilează în jurul acelei limite în timpul echilibrului termic, senzorul alternează între două valori diferite de corecție, ceea ce produce salturile rectangulare.

Pentru a verifica suplimentar că acestea sunt într-adevăr anomalii, le-am eliminat însumând corecțiile (ultima coloană din tabel) și aplicându-le asupra datelor. Semnalul devine din nou continuu și se potrivește mult mai bine cu teoria:

<p align="center">
  <img src="plots/ro/exp3/09_artifact_correction_comparison.png" alt="Corectare Artefacte Sesiune 3">
  <i>Figura 6. Sesiunea 3: comparație între datele originale și cele corectate. Corecția prin aplicarea corecției cumulative restabilește continuitatea semnalului și îmbunătățește concordanța cu teoria (R² crește de la 0,028 la 0,662, iar Pearson r de la +0,168 la −0,814).</i>
</p>

În ceea ce privește întrebarea despre ESP32, răspunsul se află în secțiunea următoare.

### Compararea sesiunilor

<p align="center">
  <img src="plots/ro/exp1/08_cross_run_comparison.png" alt="Comparatia dintre Sesiuni">
  <i>Figura 7. Comparație între sesiuni: reziduurile față de predicția teoretică pentru cele trei sesiuni, împreună cu liniile care indică eroarea sistematică medie. Sesiunea 1 (albastru) are cea mai mică eroare sistematică și cea mai mică variație.</i>
</p>

| Indicator | Sesiunea 1 | Sesiunea 2 | Sesiunea 3 |
|---|---|---|---|
| n citiri | 153 | 195 | 240 |
| Pantă empirică (%/°C) | −1.486 | −1.986 | +0.108 |
| Pantă teoretică (%/°C) | −1.997 | −2.723 | −2.036 |
| R² (regresie) | 0.9534 | 0.9460 | 0.0283 |
| RMSE față de teorie (%) | 3.71 | 6.10 | 11.77 |
| Reziduu mediu (%) | +3.38 | +5.80 | +10.64 |
| Limite de concordanță 95 % (%) | [+0.41; +6.36] | [+2.10; +9.50] | [+0.75; +20.53] |

*Tabelul 4. Comparație statistică între sesiuni (fazele curate).*

Punând cele trei sesiuni una lângă alta, reziduul mediu crește de la +3,38 % (Sesiunea 1), la +5,80 % (Sesiunea 2), apoi la +10,64 % (Sesiunea 3). Testele t pentru eșantioane independente, aplicate fiecărei perechi de sesiuni, au dat p < 0,001, deci sesiunile diferă într-adevăr între ele. Cred că cea mai mare parte a acestei diferențe se datorează condițiilor inițiale distincte: temperatura și umiditatea de la începutul fiecărei rulări stabilesc panta curbei teoretice cu care sunt comparate toate celelalte valori.

Acum, despre ESP32. În Sesiunile 1 și 2, placa s-a aflat în interiorul cutiei, iar în Sesiunea 3 nu. Dacă încălzirea produsă de placă ar fi afectat citirile, mutarea ei în exterior ar fi trebuit să reducă eroarea sistematică, dar acest lucru nu s-a întâmplat. Asta sugerează că supraîncălzirea ESP32 nu a influențat semnificativ senzorul.

## Limitări

Cea mai mare limitare a acestui studiu este, în mod firesc, dimensiunea eșantionului. Un studiu cu `n=1` ar putea indica doar existența unui exemplar defect al senzorului DHT11, nu o problemă a senzorului ca model.

De asemenea, cutiile în care s-au efectuat testele ar putea fi sigilate mai bine, ceea ce ar face rezultatele mai robuste. Dacă umezeala ar putea pătrunde sau ieși din mediul de testare, relația dintre aceasta și temperatura sistemului ar fi, desigur, compromisă.

## Concluzii

Așadar, cât de bine respectă legile fizicii un senzor care costă sub 2 USD? Destul de bine, cu câteva rezerve. După trei sesiuni (fiecare cu un montaj mai bun decât cel anterior), iată ce am constatat:

- **Urmărește tendința teoretică, dar indică valori prea mari.** DHT11 urmărește curba teoretică cu o corelație liniară excelentă în Sesiunile 1 și 2 (R² ≈ 0,95), dar supraestimează umiditatea relativă: eroarea sistematică medie crește de la +3,38 % UR (Sesiunea 1) la +5,80 % UR (Sesiunea 2), limitele de concordanță Bland–Altman sunt pozitive pe întregul interval, iar testul t exclude posibilitatea unei simple întâmplări (p < 0,001) în fiecare sesiune.
- **Eroarea sistematică nu este constantă.** Panta măsurată este mai puțin abruptă decât cea teoretică, așa că, pe măsură ce temperatura crește peste valoarea inițială, senzorul se îndepărtează tot mai mult de predicția teoretică.
- **Există o anomalie în jurul valorii de 34–35 °C.** Senzorul produce salturi rectangulare simultane în ambele canale (ΔT = ±2,9 °C, ΔUR = ∓2,0 %), identice ca amplitudine și alternând ca direcție, la aceeași temperatură în toate cele trei sesiuni. Atribui acest comportament unui prag din tabelul intern de calibrare al senzorului.
- **ESP32 nu este de vină.** Mutarea plăcii în afara cutiei (Sesiunea 3) nu a eliminat salturile și nici nu a redus semnificativ eroarea sistematică, ceea ce indică faptul că principala sursă a abaterii este calibrarea proprie a senzorului.

Contează toate acestea? Depinde la ce vreți să folosiți senzorul. Analizele senzorilor ieftini pentru monitorizarea calității aerului constată în mod repetat că performanța lor depinde de condițiile de funcționare și că este necesară calibrarea în raport cu un instrument de referință [[8](#ref-8)]. Cu toate acestea, majoritatea sistemelor IoT de monitorizare analizate în [[9](#ref-9)] au fost instalate fără nicio calibrare. DHT11 nu face excepție. Pentru o stație meteo de hobby sau un proiect de casă inteligentă, o abatere de câteva procente nu este o problemă majoră. Dar nu m-aș baza pe el pentru a verifica, de exemplu, condițiile dintr-o sală de operație, unde standarde precum ANSI/ASHRAE 170 definesc intervalele care trebuie menținute (dacă abaterile mici afectează efectiv pacienții este o altă discuție: un studiu care a analizat 14.519 intervenții chirurgicale nu a găsit o legătură semnificativă cu ratele de infecție [[10](#ref-10)]). Erorile sistematice măsurate de mine (+3,38 și +5,80 % UR) sunt comparabile cu acuratețea de ±5 % UR promisă de senzor, iar limitele de concordanță depășesc cu mult această valoare.

Toate acestea trebuie privite ținând cont de limitările menționate mai sus: un singur senzor, o cutie construită acasă și un model teoretic folosit în locul unui instrument de referință.

### Direcții viitoare

Dacă voi reveni vreodată la acest experiment, iată ce mi-ar plăcea să fac:

- **Adăugarea unei referințe.** Repetarea experimentului alături de senzori mai buni, precum DHT22 și SHT31 (±0,3 °C, ±2 % UR), care ar putea servi drept referință internă pentru cuantificarea erorii absolute a DHT11. Și alți cercetători au abordat subiecte similare: Koestoer et al. au propus o metodă simplă de calibrare a măsurătorilor de umiditate ale DHT22 pentru climate tropicale [[6](#ref-6)], iar Yulizar et al. au comparat DHT11, DHT22 și DS18B20 pentru măsurarea temperaturii, atât în laborator, cât și într-un test de teren de 24 de ore, folosind datele unei stații meteorologice drept referință [[7](#ref-7)].
- **Investigarea anomaliei.** Studierea detaliată a intervalului critic 34–36 °C, folosind un control termic activ (de exemplu, încălzire PWM), pentru a determina exact unde se află pragul intern.
- **Închiderea buclei de control.** Extinderea sistemului într-un controler real de microclimat cu buclă închisă, folosind un ventilator și un element de încălzire.
- **Urmărirea în timp.** Repetarea sesiunilor pe parcursul mai multor zile pentru a măsura deriva și a afla mai multe despre stabilitatea pe termen lung a senzorului.


## Referințe

1. <a id="ref-1" name="ref-1"></a>O. A. Alduchov and R. E. Eskridge, "Improved Magnus form approximation of saturation vapor pressure," *Journal of Applied Meteorology*, vol. 35, no. 4, pp. 601–609, Apr. 1996. doi: [`10.1175/1520-0450(1996)035<0601:IMFAOS>2.0.CO;2`](<https://doi.org/10.1175/1520-0450%281996%29035%3C0601:IMFAOS%3E2.0.CO;2>)
2. <a id="ref-2" name="ref-2"></a>A. L. Buck, "New equations for computing vapor pressure and enhancement factor," *Journal of Applied Meteorology*, vol. 20, no. 12, pp. 1527–1532, Dec. 1981. doi: [`10.1175/1520-0450(1981)020<1527:NEFCVP>2.0.CO;2`](<https://doi.org/10.1175/1520-0450%281981%29020%3C1527:NEFCVP%3E2.0.CO;2>)
3. <a id="ref-3" name="ref-3"></a>C. F. Bohren and B. A. Albrecht, *Atmospheric Thermodynamics*, 2nd ed. Oxford, UK: Oxford University Press, 2023, ISBN 978-0-19-887270-2.
4. <a id="ref-4" name="ref-4"></a>J. M. Bland and D. G. Altman, "Statistical methods for assessing agreement between two methods of clinical measurement," *The Lancet*, vol. 327, no. 8476, pp. 307–310, Feb. 1986. doi: [10.1016/S0140-6736(86)90837-8](https://doi.org/10.1016/S0140-6736(86)90837-8)
5. <a id="ref-5" name="ref-5"></a>D. Giavarina, "Understanding Bland Altman analysis," *Biochemia Medica*, vol. 25, no. 2, pp. 141–151, Jun. 2015. doi: [10.11613/BM.2015.015](https://doi.org/10.11613/BM.2015.015)
6. <a id="ref-6" name="ref-6"></a>R. A. Koestoer, N. Pancasaputra, I. Roihan, and Harinaldi, "A simple calibration methods of relative humidity sensor DHT22 for tropical climates based on Arduino data acquisition system," in *AIP Conference Proceedings*, vol. 2062, no. 1, art. 020009, Jan. 2019. doi: [10.1063/1.5086556](https://doi.org/10.1063/1.5086556)
7. <a id="ref-7" name="ref-7"></a>D. Yulizar et al., "Performance analysis comparison of DHT11, DHT22 and DS18B20 as temperature measurement," in *Proc. 7th Int. Conf. Science and Science Education (ICSES 2022)*, Advances in Physics Research, vol. 8, pp. 37–45, 2023. doi: [10.2991/978-94-6463-232-3_5](https://doi.org/10.2991/978-94-6463-232-3_5)
8. <a id="ref-8" name="ref-8"></a>F. Karagulian et al., "Review of the performance of low-cost sensors for air quality monitoring," *Atmosphere*, vol. 10, no. 9, art. 506, Aug. 2019. doi: [10.3390/atmos10090506](https://doi.org/10.3390/atmos10090506)
9. <a id="ref-9" name="ref-9"></a>J. Saini, M. Dutta, and G. Marques, "Indoor air quality monitoring systems based on Internet of Things: A systematic review," *International Journal of Environmental Research and Public Health*, vol. 17, no. 14, art. 4942, Jul. 2020. doi: [10.3390/ijerph17144942](https://doi.org/10.3390/ijerph17144942)
10. <a id="ref-10" name="ref-10"></a>J. B. Hammond et al., "The influence of operating room temperature and humidity on surgical site infection: A multisite ACS-NSQIP analysis," *The American Journal of Surgery*, vol. 226, no. 6, pp. 840–844, Dec. 2023. doi: [10.1016/j.amjsurg.2023.06.039](https://doi.org/10.1016/j.amjsurg.2023.06.039)
11. <a id="ref-11" name="ref-11"></a>F. W. Murray, "On the computation of saturation vapor pressure," *Journal of Applied Meteorology*, vol. 6, no. 1, pp. 203–204, Feb. 1967. doi: [`10.1175/1520-0450(1967)006<0203:OTCOSV>2.0.CO;2`](<https://doi.org/10.1175/1520-0450%281967%29006%3C0203:OTCOSV%3E2.0.CO;2>)
12. <a id="ref-12" name="ref-12"></a>O. Tetens, "Über einige meteorologische Begriffe," *Zeitschrift für Geophysik*, vol. 6, pp. 297–309, 1930.


## Mențiuni

Aceasta este lucrarea pe care am realizat-o pentru proiectul de curs la disciplina „Metode experimentale și de investigare în industrie și medicină” (**MEIIM**), Universitatea Transilvania din Brașov, anul universitar 2025/2026. Raportul original a fost redactat în limba română.

Am folosit inteligența artificială pentru a mă ajuta la traducerea textelor utilizate în scripturi, precum și pentru brainstorming-ul din etapa de concepere a acestui experiment.