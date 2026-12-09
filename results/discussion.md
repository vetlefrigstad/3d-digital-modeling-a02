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
