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
