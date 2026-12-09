# Resultater for TBA4256 oppgave 2

Dette dokumentet samler tallene rapporten trenger. Koden og figurene ligger i det offentlige repoet.

## Data

- Flis: `32-1-510-215-63.las` fra oppgave 1 (ALS, Trondheim, UTM 32N).
- Punkter i flisen: 21636394.
- Klasser fra oppgave 1, extra-bytes-feltet `class`: 1 lav vegetasjon, 2 terreng, 5 bygning, 8 tre.
- Inngang til stammefunnet: `class` i {1, 8}. Terreng til DTM: `class == 2`. Klasse 1 er vegetasjon 0–2 m over bakken (ASPRS 3 i originalen). `h_min` = 0.5 m holder plenen ute.
- Bygninger er allerede skilt ut, så vegger gir ikke sirkler.
- Utsnitt (E min, E max, N min, N max): 569080, 569280, 7034200, 7034400.
- Tre-punkter i utsnittet: 515103.

Terrengfilteret er klassifiseringen fra oppgave 1. Høyde over bakken er `h = z − DTM(x, y)`, der DTM er laveste bakkepunkt i ruter på 1.0 m. Tomme ruter får høyden fra nærmeste fylte rute. Cloth Simulation Filter kjøres ikke på nytt i denne pipelinen. Parametre som kan oppgis for CSF i CloudCompare, hvis det beskrives fra oppgave 1, er scene type, cloth resolution, iterations og classification threshold.

## Hvorfor utsnittet

Utsnittet er et område på omtrent 200 m med trær langs Nidelva / parken nord for Øya, innenfor flisen som dekker E 568800–569600 og N 7033800–7034400. Hele flisen er for stor til gjentatte parameterforsøk, og ALS treffer mest i kronene. Nedre snitt brukes nettopp fordi stammen der er mindre skjult.

## Endelige parametre

Modus: `modified`.

| Parameter | Verdi | Begrunnelse |
| --- | --- | --- |
| Høydeintervall | 0.5–4.0 m | Under krona, over den laveste vegetasjonen og biler. |
| Snittykkelse delta_h | 0.5 m | E1: 0,3 m ga 97 stammer, men median diameter 0,82 m. 0,5 m ga 54 stammer og median 0,72 m. 1,0 m ga 25 stammer og median 0,87 m. |
| DBSCAN eps / min_samples | 0.3 m / 4 | E4: 0,15 m ga 30 stammer og median 0,39 m. 0,30 m ga 60 stammer og median 0,75 m. 0,50 m ga median 0,96 m. |
| Min. punkter i klynge | 8 | Originalen krevde 200, som er tilpasset tett TLS. |
| RANSAC iterasjoner | 1000 | E3: 50 iterasjoner ga median diameter 0,82 m. 200 ga 54 stammer og median 0,72 m. 1000 ga 60 stammer og median 0,75 m. |
| RANSAC terskel | 0.2 m | E2: 0,05 m ga 14 stammer, 0,10 m ga 45 og 0,20 m ga 54. Alle tre hadde median diameter under 0,80 m. |
| RANSAC-score | inlier_count | Antall inliers, med gjennomsnittlig residual som tie-break. Frø = 42. |
| Radius | 0.05–1.0 m | Stammediameter 0.1–2.0 m. Originalen brukte r < 2 m. |
| Inliers / andel / RMS / vinkel | 6 / 0.4 / 0.15 m / 0.4 | Et godt sirkelsnitt skal ha nok punkter, lav feil og dekke flere retninger rundt senteret. |
| Senterforskyvning | 1.5 m | Forkaster sirkler der senteret ligger langt fra punktene, typisk gjerder og vegger. |
| Sammenslåing | eps 0.4 m, min 2, minst 2 snitt | Samme stamme i flere høyder. |
| Boks | margin 0.2 m, z-modus `per_trunk` | Hver stamme får sitt eget høydeintervall. Punktene hentes fra treskyen, ikke fra RANSAC-inliers. |

Kvalitetsscore, 0–1: 0.25 inlier-andel + 0.18 vinkeldekning + 0.12 RMS-score + 0.15 antall snitt (mettet ved 4) + 0.10 stabilt senter + 0.12 stabil radius + 0.08 kronebonus (tre-punkter med h > 4.0 m innen 2.0 m). De ti trærne er de med høyest score som samtidig ligger spredt i planet (startavstand 12 m, redusert hvis det ikke finnes ti så langt fra hverandre).

Observert median inlier-andel: 1.000. Teoretisk iterasjonstall N: 1. Kjøretid for dette kjøret: 0.9 s.

## Ti trær

| ID | E (m) | N (m) | D (m) | D min | D max | Snitt | Bokshøyde (m) | z min | z max | h min | h max | Inlier | RMS (m) | Vinkel | Score | Punkter |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 569093.546 | 7034207.077 | 1.463 | 1.061 | 1.670 | 3 | 2.500 | 12.940 | 15.440 | 0.500 | 3.000 | 1.000 | 0.070 | 0.500 | 0.693 | 129 |
| 8 | 569204.901 | 7034285.829 | 0.526 | 0.395 | 0.658 | 2 | 3.000 | 9.840 | 12.840 | 1.000 | 4.000 | 0.981 | 0.082 | 0.708 | 0.699 | 48 |
| 15 | 569088.054 | 7034306.898 | 0.712 | 0.617 | 0.806 | 2 | 1.000 | 10.390 | 11.390 | 1.500 | 2.500 | 0.971 | 0.106 | 0.750 | 0.700 | 53 |
| 16 | 569143.274 | 7034367.225 | 0.614 | 0.433 | 0.889 | 3 | 2.500 | 9.430 | 11.930 | 1.500 | 4.000 | 1.000 | 0.079 | 0.667 | 0.703 | 94 |
| 17 | 569103.512 | 7034339.444 | 0.588 | 0.574 | 0.602 | 2 | 2.500 | 9.540 | 12.040 | 1.500 | 4.000 | 0.900 | 0.110 | 0.833 | 0.737 | 64 |
| 18 | 569155.459 | 7034274.544 | 0.655 | 0.647 | 0.663 | 2 | 1.500 | 12.680 | 14.180 | 1.500 | 3.000 | 0.940 | 0.111 | 0.875 | 0.774 | 72 |
| 22 | 569189.355 | 7034331.910 | 0.563 | 0.505 | 0.620 | 2 | 1.000 | 10.460 | 11.460 | 2.000 | 3.000 | 0.978 | 0.093 | 0.792 | 0.701 | 45 |
| 38 | 569273.647 | 7034326.063 | 0.589 | 0.493 | 0.685 | 2 | 1.000 | 11.310 | 12.310 | 2.500 | 3.500 | 1.000 | 0.085 | 0.792 | 0.763 | 32 |
| 46 | 569121.322 | 7034298.867 | 0.457 | 0.320 | 0.593 | 2 | 1.000 | 11.540 | 12.540 | 3.000 | 4.000 | 0.979 | 0.083 | 0.708 | 0.717 | 35 |
| 52 | 569100.733 | 7034266.465 | 0.579 | 0.570 | 0.589 | 2 | 1.000 | 11.690 | 12.690 | 3.000 | 4.000 | 0.962 | 0.085 | 0.750 | 0.745 | 37 |


Diameter er 2 ganger median radius over snittene. Min og max er 2 ganger minste og største godkjente radius. Bokshøyde er z_max − z_min for boksen. h er høyde over bakken.

## Alle godkjente stammer

Antall: 60. Median diameter: 0.745 m. Gjennomsnittlig inlier-andel blant godkjente sirkler: 0.900.

## Eksperimenter

| Forsøk | Parameter | Verdi | Stammer | Godkjent | Median D (m) | Inlier | Tid (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E1 | delta_h | 0.3 | 97 | 97 | 0.820 | 0.920 | 0.670 |
| E1 | delta_h | 0.5 | 54 | 54 | 0.717 | 0.892 | 0.430 |
| E1 | delta_h | 1.0 | 27 | 25 | 0.874 | 0.881 | 0.350 |
| E2 | threshold_dis | 0.05 | 14 | 14 | 0.624 | 0.588 | 0.370 |
| E2 | threshold_dis | 0.1 | 45 | 45 | 0.661 | 0.702 | 0.410 |
| E2 | threshold_dis | 0.2 | 54 | 54 | 0.717 | 0.892 | 0.420 |
| E3 | max_iter | 50 | 62 | 60 | 0.818 | 0.875 | 0.320 |
| E3 | max_iter | 200 | 54 | 54 | 0.717 | 0.892 | 0.410 |
| E3 | max_iter | 1000 | 60 | 60 | 0.745 | 0.900 | 0.900 |
| E4 | eps | 0.15 | 42 | 30 | 0.394 | 0.983 | 0.610 |
| E4 | eps | 0.3 | 60 | 60 | 0.745 | 0.900 | 0.900 |
| E4 | eps | 0.5 | 36 | 36 | 0.964 | 0.874 | 0.800 |
| E5 | mode | legacy | 0 | 0 | – | – | 0.070 |
| E5 | mode | modified | 60 | 60 | 0.745 | 0.900 | 0.950 |


## Klasse 8 mot klassene 1 og 8

Sammenligningen under bruker samme kode og samme parametre: snittykkelse 0,3 m, RANSAC-terskel 0,20 m, 200 iterasjoner og DBSCAN eps 0,30 m. Den eneste forskjellen er inngangsklassen. `h_min` er 0,5 m i begge, så plen under 0,5 m er ute.

| | Klasse 8 | Klasse 1 og 8 |
| --- | --- | --- |
| Godkjente stammer | 83 | 97 |
| Median diameter | 0,781 m | 0,820 m |
| Godkjente sirkler | 708 | 870 |
| Høydeintervall for godkjente sirkler | 0,5–4,0 m | 0,5–4,0 m |
| Godkjente sirkler med snitt under 2 m | 17 | 162 |

Punkter per snitt under 2 m, samme snittkanter:

| Snitt (m) | Klasse 8 | Klasse 1 og 8 |
| --- | --- | --- |
| 0,5–0,8 | 22 | 4964 |
| 0,8–1,1 | 13 | 4274 |
| 1,1–1,4 | 30 | 1618 |
| 1,4–1,7 | 160 | 1869 |
| 1,7–2,0 | 378 | 2045 |

Klasse 8 har nesten ingen returer under 2 m, fordi klasse 1 er vegetasjonsbåndet 0–2 m fra oppgave 1. Med klasse 1 kommer de lave stamme- og buskreturene med. Søkevinduet er fortsatt 0,5–4,0 m, men det ligger nå en reell mengde sirkler under 2 m: 46 godkjente i 0,5–0,8 m, mot 1 da bare klasse 8 ble brukt.

Median diameter ved 0,3 m snitt blir 0,82 m, like over grensen i valgregelen. Derfor er tabellene og figurene under kjørt med 0,5 m snitt og 1000 iterasjoner, ikke med 0,3 m. Det kjøret har 60 stammer og median diameter 0,745 m. Godkjente sirkler spenner fortsatt over h 0,5–4,0 m, og 124 av 690 ligger i snitt under 2 m. Punkter per snitt under 2 m er da 8285 (0,5–1,0 m), 3292 (1,0–1,5 m) og 3193 (1,5–2,0 m).

## Hva eksperimentene endret

Utsnittet er E 569080–569280 og N 7034200–7034400. Valgregelen er flest stammer med median diameter i intervallet 0,15–0,80 m. Hvert forsøk tar med seg vinneren fra forrige forsøk.

- E1, snittykkelse, med terskel 0,20 m og 200 iterasjoner: 0,3 m gir 97 stammer og median diameter 0,82 m. 0,5 m gir 54 stammer og 0,72 m. 1,0 m gir 25 stammer og 0,87 m. 0,3 m og 1,0 m faller utenfor diameterintervallet. 0,5 m ble beholdt.
- E2, RANSAC-terskel, med snitt 0,5 m: 0,05 m gir 14 stammer og gjennomsnittlig inlier-andel 0,59. 0,10 m gir 45 stammer og 0,70. 0,20 m gir 54 stammer og 0,89. Alle tre har median diameter mellom 0,62 og 0,72 m, så regelen valgte 0,20 m. Terskelen er stor nok til at de fleste punktene i en liten klynge blir inliers. Radius, vinkeldekning og senterforskyvning gjør resten av silingen.
- E3, iterasjoner, med snitt 0,5 m og terskel 0,20 m: 50 gir 60 stammer og median diameter 0,82 m. 200 gir 54 stammer og 0,72 m. 1000 gir 60 stammer og 0,75 m. 50 faller utenfor diameterintervallet. 1000 gir flere stammer enn 200 og er fortsatt under 0,80 m, så 1000 ble beholdt. Teoretisk iterasjonstall er cirka 35 når inlier-andelen er 0,5, og cirka 169 når den er 0,3 (p = 0,99 og tre punkter i hvert trekk). Når andelen blant godkjente sirkler er nær 1, sier formelen at ett trekk holder.
- E4, DBSCAN eps, med de verdiene over: 0,15 m gir 30 stammer og median diameter 0,39 m. 0,30 m gir 60 stammer og 0,75 m. 0,50 m gir 36 stammer og 0,96 m. 0,30 m ble beholdt. Liten eps deler tverrsnittet. Stor eps slår sammen nabokroner til en for stor sirkel.
- E5: legacy-kjøringen bruker rå z, punktkravene fra kurskoden (minst 200 punkter i klyngen, 500 inliers, 50 i de laveste snittene) og ett felles z-intervall. Den finner 0 stammer. Den endrede pipelinen finner 60. ALS-klyngene har titalls punkter.

De ti trærne er de med høyest kvalitetsscore som samtidig ligger spredt i utsnittet. Startavstanden er 12 m. Diameteren er to ganger medianradiusen over snittene. Bokshøyden er høyden på de snittene som ble godkjent, ikke treets fulle høyde.

## Hvorfor sirkelen til tre 1 ikke ligger på punktene

Det gjelder fortsatt, og det er to ulike tre.

**Det gamle tre 1** står på E 569155,51, N 7034274,52. Med klasse 1 og 8 er det tre 18, fem centimeter unna, diameter 0,655 m. Figuren `figures/trees/tree_18.png` viser fortsatt punktene sør for sirkelen. De to godkjente snittene er h 1,5–2,0 m (radius 0,323 m, inlier-andel 0,94, senterforskyvning 0,15 m) og h 2,5–3,0 m (radius 0,331 m, inlier-andel 0,94, senterforskyvning 0,20 m). Tilpasningen treffer altså sine egne inliers.

Plottet tegner ikke de inlierne. Det tegner én sirkel med median senter og median radius, og punktene er returene i boksen i et bånd rundt midten av stammens høydeintervall. For tre 18 er midten h = 2,25 m og båndet ±0,38 m, altså h 1,88–2,63 m. Det er mellom de to godkjente snittene. De ti punktene i båndet har median 0,42 m sør for sirkelsenteret, mens radiusen er 0,33 m, så de ligger utenfor sirkelen som blir tegnet. I det gamle kjøret var samme tre id 1, med fire snitt fra h 1,4 til 3,5 m og radier 0,185–0,332 m. Båndet rundt h = 2,45 m traff heller ikke de godkjente snittene. Inlier-andelen der var 0,96–1,00.

**Det nye tre 1** er et annet tre, E 569093,55, N 7034207, diameter 1,46 m. Der stemmer heller ikke den tegnede sirkelen med punktene, og årsaken er selve tilpasningen. Tre snitt har radius 0,835 m, 0,732 m og 0,530 m. Alle klyngepunktene ligger innenfor RANSAC-terskelen 0,20 m (inlier-andel 1,00), men de dekker bare halve omkretsen (vinkeldekning 0,50–0,58) og senteret ligger 0,38–0,71 m fra punktene. Filteret slipper gjennom vinkeldekning ned til 0,40 og senterforskyvning opp til 1,5 m, så en ensidig bue kan bli en stor sirkel med tomt senter. Figuren tegner medianen av de tre radiene, 0,73 m, så inlierne fra det minste og det største snittet kan ikke alle ligge på den ene sirkelen.


## Kjente feil

ALS treffer sjelden selve stammen, så noen ekte trær mangler punkter under 4 m og blir ikke funnet. Lyktestolper og tynne stolper kan fortsatt ligne en liten sirkel. Gjerder gir en bue eller en linje; vinkeldekning og senterforskyvning skal fjerne de fleste. Tette kroner kan gi en klynge som ikke er en stamme. Boksen dekker det høydeintervallet der sirkler ble funnet, ikke hele trehøyden.

## Repo

https://github.com/vetlefrigstad/3d-digital-modeling-a02
