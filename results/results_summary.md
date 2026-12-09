# Resultater for TBA4256 oppgave 2

Dette dokumentet samler tallene rapporten trenger. Koden og figurene ligger i det offentlige repoet.

## Data

- Flis: `32-1-510-215-63.las` fra oppgave 1 (ALS, Trondheim, UTM 32N).
- Punkter i flisen: 21636394.
- Klasser fra oppgave 1, extra-bytes-feltet `class`: 1 lav vegetasjon, 2 terreng, 5 bygning, 8 tre.
- Inngang til stammefunnet: `class == 8`. Terreng til DTM: `class == 2`.
- Bygninger er allerede skilt ut, så vegger gir ikke sirkler.
- Utsnitt (E min, E max, N min, N max): 569080, 569280, 7034200, 7034400.
- Tre-punkter i utsnittet: 416674.

Terrengfilteret er klassifiseringen fra oppgave 1. Høyde over bakken er `h = z − DTM(x, y)`, der DTM er laveste bakkepunkt i ruter på 1.0 m. Tomme ruter får høyden fra nærmeste fylte rute. Cloth Simulation Filter kjøres ikke på nytt i denne pipelinen. Parametre som kan oppgis for CSF i CloudCompare, hvis det beskrives fra oppgave 1, er scene type, cloth resolution, iterations og classification threshold.

## Hvorfor utsnittet

Utsnittet er et område på omtrent 200 m med trær langs Nidelva / parken nord for Øya, innenfor flisen som dekker E 568800–569600 og N 7033800–7034400. Hele flisen er for stor til gjentatte parameterforsøk, og ALS treffer mest i kronene. Nedre snitt brukes nettopp fordi stammen der er mindre skjult.

## Endelige parametre

Modus: `modified`.

| Parameter | Verdi | Begrunnelse |
| --- | --- | --- |
| Høydeintervall | 0.5–4.0 m | Under krona, over den laveste vegetasjonen og biler. |
| Snittykkelse delta_h | 0.3 m | E1: 0,3 m ga flest stammer (57) med troverdig median diameter. 1,0 m ga 10. |
| DBSCAN eps / min_samples | 0.3 m / 4 | E4: 0,15 m ga små sirkler og færre stammer, 0,50 m ga median diameter over 0,80 m. 0,30 m ble beholdt. |
| Min. punkter i klynge | 8 | Originalen krevde 200, som er tilpasset tett TLS. |
| RANSAC iterasjoner | 200 | E3: 200 iterasjoner. 1000 endret tallet med én stamme og løftet median diameter over 0,80 m. |
| RANSAC terskel | 0.2 m | E2: 0,20 m ga flest stammer innenfor diametergrensen. Inlier-andelen blir høy, og de andre filtrene siler. |
| RANSAC-score | inlier_count | Antall inliers, med gjennomsnittlig residual som tie-break. Frø = 42. |
| Radius | 0.05–1.0 m | Stammediameter 0.1–2.0 m. Originalen brukte r < 2 m. |
| Inliers / andel / RMS / vinkel | 6 / 0.4 / 0.15 m / 0.4 | Et godt sirkelsnitt skal ha nok punkter, lav feil og dekke flere retninger rundt senteret. |
| Senterforskyvning | 1.5 m | Forkaster sirkler der senteret ligger langt fra punktene, typisk gjerder og vegger. |
| Sammenslåing | eps 0.4 m, min 2, minst 2 snitt | Samme stamme i flere høyder. |
| Boks | margin 0.2 m, z-modus `per_trunk` | Hver stamme får sitt eget høydeintervall. Punktene hentes fra treskyen, ikke fra RANSAC-inliers. |

Kvalitetsscore, 0–1: 0.25 inlier-andel + 0.18 vinkeldekning + 0.12 RMS-score + 0.15 antall snitt (mettet ved 4) + 0.10 stabilt senter + 0.12 stabil radius + 0.08 kronebonus (tre-punkter med h > 4.0 m innen 2.0 m). De ti trærne er de med høyest score som samtidig ligger spredt i planet (startavstand 12 m, redusert hvis det ikke finnes ti så langt fra hverandre).

Observert median inlier-andel: 1.000. Teoretisk iterasjonstall N: 1. Kjøretid for dette kjøret: 0.4 s.

## Ti trær

| ID | E (m) | N (m) | D (m) | D min | D max | Snitt | Bokshøyde (m) | z min | z max | h min | h max | Inlier | RMS (m) | Vinkel | Score | Punkter |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 569126.104 | 7034255.630 | 0.605 | 0.506 | 0.704 | 2 | 0.600 | 11.660 | 12.260 | 1.400 | 2.000 | 0.962 | 0.097 | 0.875 | 0.717 | 69 |
| 1 | 569155.510 | 7034274.521 | 0.542 | 0.370 | 0.664 | 4 | 2.100 | 12.580 | 14.680 | 1.400 | 3.500 | 1.000 | 0.097 | 0.708 | 0.764 | 113 |
| 13 | 569085.068 | 7034309.151 | 0.528 | 0.500 | 0.556 | 2 | 0.600 | 11.110 | 11.710 | 2.300 | 2.900 | 0.957 | 0.103 | 0.750 | 0.728 | 34 |
| 14 | 569097.277 | 7034226.556 | 0.423 | 0.395 | 0.450 | 2 | 0.600 | 13.910 | 14.510 | 2.300 | 2.900 | 1.000 | 0.072 | 0.708 | 0.756 | 24 |
| 17 | 569181.159 | 7034214.992 | 0.483 | 0.475 | 0.491 | 2 | 0.600 | 13.880 | 14.480 | 2.300 | 2.900 | 0.978 | 0.094 | 0.792 | 0.761 | 39 |
| 32 | 569138.448 | 7034354.767 | 0.390 | 0.385 | 0.395 | 2 | 0.600 | 12.210 | 12.810 | 2.600 | 3.200 | 1.000 | 0.074 | 0.625 | 0.777 | 21 |
| 53 | 569240.373 | 7034207.505 | 0.829 | 0.649 | 0.919 | 3 | 1.100 | 14.330 | 15.430 | 2.900 | 4.000 | 0.952 | 0.095 | 0.750 | 0.734 | 78 |
| 67 | 569263.850 | 7034360.867 | 0.441 | 0.414 | 0.468 | 2 | 0.800 | 11.530 | 12.330 | 3.200 | 4.000 | 1.000 | 0.082 | 0.583 | 0.718 | 38 |
| 72 | 569205.956 | 7034379.448 | 0.601 | 0.590 | 0.612 | 2 | 0.600 | 11.040 | 11.640 | 3.200 | 3.800 | 0.967 | 0.108 | 0.667 | 0.730 | 27 |
| 77 | 569188.596 | 7034379.825 | 0.419 | 0.370 | 0.468 | 2 | 0.500 | 11.280 | 11.780 | 3.500 | 4.000 | 1.000 | 0.085 | 0.708 | 0.729 | 25 |


Diameter er 2 ganger median radius over snittene. Min og max er 2 ganger minste og største godkjente radius. Bokshøyde er z_max − z_min for boksen. h er høyde over bakken.

## Alle godkjente stammer

Antall: 83. Median diameter: 0.781 m. Gjennomsnittlig inlier-andel blant godkjente sirkler: 0.929.

## Eksperimenter

| Forsøk | Parameter | Verdi | Stammer | Godkjent | Median D (m) | Inlier | Tid (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E1 | delta_h | 0.3 | 57 | 57 | 0.757 | 0.735 | 0.400 |
| E1 | delta_h | 0.5 | 32 | 31 | 0.662 | 0.703 | 0.310 |
| E1 | delta_h | 1.0 | 10 | 10 | 0.638 | 0.699 | 0.260 |
| E2 | threshold_dis | 0.05 | 28 | 28 | 0.621 | 0.604 | 0.330 |
| E2 | threshold_dis | 0.1 | 57 | 57 | 0.757 | 0.735 | 0.360 |
| E2 | threshold_dis | 0.2 | 83 | 83 | 0.781 | 0.929 | 0.390 |
| E3 | max_iter | 50 | 78 | 78 | 0.791 | 0.915 | 0.300 |
| E3 | max_iter | 200 | 83 | 83 | 0.781 | 0.929 | 0.390 |
| E3 | max_iter | 1000 | 84 | 84 | 0.808 | 0.938 | 0.830 |
| E4 | eps | 0.15 | 21 | 16 | 0.400 | 0.997 | 0.180 |
| E4 | eps | 0.3 | 83 | 83 | 0.781 | 0.929 | 0.390 |
| E4 | eps | 0.5 | 69 | 69 | 0.916 | 0.885 | 0.370 |
| E5 | mode | legacy | 0 | 0 | – | – | 0.020 |
| E5 | mode | modified | 83 | 83 | 0.781 | 0.929 | 0.390 |


## Hva eksperimentene endret

Utsnittet er E 569080–569280 og N 7034200–7034400, 200 m × 200 m, nord i flisen. Trepunktene ligger der i atskilte grupper. Under 1,5 m over bakken er det nesten ingen treff: 22 punkter i 0,50–0,80 m og 13 punkter i 0,80–1,10 m. Fra 2 m øker tettheten, og snittet 3,50–3,80 m har 6978 punkter. ALS treffer kronene. Sirklene blir derfor funnet i nedre del av krona, og bokshøyden blir høyden på de snittene som ble godkjent. For de ti trærne er den 0,5–2,1 m, ikke treets fulle høyde.

Valgregelen mellom forsøkene var flest stammer med median diameter i intervallet 0,15–0,80 m.

- E1, snittykkelse: 0,3 m gir 57 stammer og median diameter 0,76 m. 0,5 m gir 31 stammer og 0,66 m. 1,0 m gir 10 stammer og 0,64 m. Tynnere snitt gir flere høyder der samme stamme kan få en sirkel. 0,3 m ble beholdt.
- E2, RANSAC-terskel: 0,05 m gir 28 stammer og gjennomsnittlig inlier-andel 0,60. 0,10 m gir 57 stammer og 0,73. 0,20 m gir 83 stammer og 0,93. Median diameter er fortsatt under 0,80 m, så regelen valgte 0,20 m. RMS ligger likevel rundt 0,1 m. Terskelen er stor nok til at de fleste punktene i en liten klynge blir inliers, og radius, vinkeldekning og senterforskyvning gjør silingen.
- E3, iterasjoner: 50 gir 78 stammer, 200 gir 83, og 1000 gir 84. Ved 1000 iterasjoner er median diameter 0,81 m, like over grensen i valgregelen. 200 ble beholdt. Teoretisk iterasjonstall er cirka 35 når inlier-andelen er 0,5, og cirka 169 når den er 0,3 (p = 0,99 og tre punkter i hvert trekk). Når andelen blant godkjente sirkler er nær 1, sier formelen at ett trekk holder. 200 iterasjoner dekker de lavere andelene.
- E4, DBSCAN eps: 0,15 m gir 16 stammer og median diameter 0,40 m. 0,30 m gir 83 stammer og 0,78 m. 0,50 m gir 69 stammer og 0,92 m, som er utenfor diameterintervallet. 0,30 m ble beholdt. Liten eps deler tverrsnittet. Stor eps slår sammen nabokroner til en for stor sirkel.
- E5: legacy-kjøringen bruker rå z, punktkravene fra kurskoden (minst 200 punkter i klyngen, 500 inliers, 50 i de laveste snittene) og ett felles z-intervall. Den finner 0 stammer. Den endrede pipelinen finner 83. ALS-klyngene har titalls punkter.

De ti trærne er de med høyest kvalitetsscore som samtidig ligger spredt i utsnittet. Startavstanden er 12 m, og den senkes hvis det ikke finnes ti stammer så langt fra hverandre. Diameteren er to ganger medianradiusen over snittene. For de ti trærne ligger den mellom 0,39 m og 0,83 m. Flere har bare to snitt. Tre 1 har fire snitt og bokshøyde 2,1 m.

Stolper kan fortsatt ligne en liten sirkel. En krone som bare er truffet i en bue, kan gi en sirkel som ligger litt ved siden av punktene. Gjerder skal falle ut på vinkeldekning og på kravet om at senteret ligger nær punktene. Tette kroner under 4 m kan bli med, fordi det er der punktskyen faktisk har målinger.

Hele LAS-filen leses på noen sekunder. Selve stammefunnet på det cachede utsnittet tar under ett sekund. Eksperimentene E1–E5 tok til sammen noen sekunder.


## Kjente feil

ALS treffer sjelden selve stammen, så noen ekte trær mangler punkter under 4 m og blir ikke funnet. Lyktestolper og tynne stolper kan fortsatt ligne en liten sirkel. Gjerder gir en bue eller en linje; vinkeldekning og senterforskyvning skal fjerne de fleste. Tette kroner kan gi en klynge som ikke er en stamme. Boksen dekker det høydeintervallet der sirkler ble funnet, ikke hele trehøyden.

## Repo

https://github.com/vetlefrigstad/3d-digital-modeling-a02
