# Audyt modeli samolotów: Fokker E.V, Fokker D.VII, Albatros, PZL.37 Łoś, Bristol F.2B

Data: 2026-12-23. Zakres: modele GLB z `public/models/`, źródła `.blend` i skrypty z `tools/aircraft/`, kod
symulatora z `src/`. W ramach samego audytu nie zmieniono żadnego modelu ani kodu.

**Aktualizacja z tego samego dnia: naprawiono kolizje (G-01–G-04, G-22), kolejność pękania (AL-02, LO-01,
LO-02) i wprowadzono wytrzymałość zależną od kierunku (część G-05).** Opisy tych błędów pokazują stan
sprzed naprawy i wynik po niej. Oceny, testy funkcjonalne i kolejność napraw podają stan obecny. Wyglądu,
animacji i danych lotu nie ruszano.

## 1. Wynik

| Samolot | Wizualna | Historyczna | Animacyjna | Kolizje i fizyka | Destrukcja | **Ogółem** |
|---|---|---|---|---|---|---|
| Fokker E.V | 72 | 75 | 35 | 10 | 5 | **35 %** |
| Fokker D.VII | 74 | 78 | 65 | 75 | 63 | **71 %** (było 62) |
| Albatros D.II | 0 | 0 | 0 | 0 | 0 | **0 %: modelu nie ma** |
| Albatros B.II (zbadany zastępczo) | 72 | 74 | 60 | 65 | 61 | **66 %** (było 52) |
| PZL.37B Łoś | 70 | 72 | 65 | 65 | 60 | **66 %** (było 57) |
| Bristol F.2B | 62 | 75 | 35 | 15 | 5 | **34 %** (było 33) |

Ogółem = 20 % wizualna + 15 % historyczna + 15 % animacyjna + 25 % kolizje + 25 % destrukcja. Oceny są
moją oceną ekspercką opartą na pomiarach z tego dokumentu, nie wynikiem automatycznego testu.

Najważniejsze wnioski:

1. **Albatros D.II nie istnieje w projekcie.** Jest Albatros B.II, inny samolot: dwumiejscowy, 12,80 m
   rozpiętości zamiast 8,5 m.
2. **Fokker E.V i Bristol F.2B nie latają.** Mają model, pivoty i siatki kolizji, ale brak im danych lotu.
   Nie działają więc fizyka, kolizje, uszkodzenia ani animacja.
3. **Kolizje: naprawione.** Kod czytał promień kadłuba jako średnicę, koperty trzech samolotów były za duże
   (Bristol: 35 m zamiast 12 m), a kadłub wraku dotykał ziemi kilkoma punktami. Wrak Albatrosa stał 3,2 m w
   ziemi; teraz kadłuby wszystkich trzech badanych wraków leżą na powierzchni.
4. **Kolejność pękania przy twardym lądowaniu: naprawiona.** Silnik Albatrosa i skrzydło Łosia odpadały przed
   podwoziem; teraz pierwsze ustępuje podwozie.
5. Rozpad działa i wynika z sił. Brakuje mu jednak efektów wizualnych, odkształceń, uszkodzeń częściowych
   i zderzeń dwóch samolotów. Specyfikacja projektu świadomie je wyłączyła.

## 2. Metoda i ograniczenia

| Co sprawdzono | Jak |
|---|---|
| Siatki, UV, materiały, hierarchia, pivoty | Własny skrypt czytający GLB; odczyt `.blend` w Blenderze 4.5.9 |
| Wygląd | Rendery GLB w Blenderze z 4 stron; E.V dodatkowo w symulatorze |
| Zgodność historyczna | Plany i zdjęcia z `tools/aircraft/*/reference/`, README modeli, źródła internetowe (rozdz. 12) |
| Walidatory projektu | `validate.mjs`: 5 z 5 bez błędów |
| Testy projektu, przed naprawą | 588 z 589 zaliczonych. Niezaliczony `zz-sink.test.ts` to nieśledzony plik diagnostyczny, który zawsze zgłasza błąd |
| Testy projektu, po naprawach | 677 z 678 zaliczonych przy limicie 30 s na test; niezaliczony `zz-sink` jak wyżej. Przy domyślnym limicie 5 s na obciążonym komputerze niektóre długie testy przekraczają czas |
| 14 scenariuszy | Bez grafiki, na kodzie symulatora, na płaskim terenie: D.VII, Albatros B.II, Łoś |
| Błąd rozmiaru kolizji | Próba kontrolna: ta sama katastrofa z rozmiarem obecnym i poprawionym tylko w pamięci |

**Nie sprawdzono:**

- FPS i czasu klatki: panel przeglądarki był ukryty, więc pomiar byłby niewiarygodny;
- wyglądu katastrofy na ekranie: przebieg znam z liczb, nie z obrazu;
- zwalniania pamięci GPU po usunięciu szczątków;
- kosztu procesora dla kolizji i szczątków;
- upadku na ziemię po przeciągnięciu lub korkociągu.

W całym raporcie „**Blender**" oznacza skrypty `tools/aircraft/<id>/*.py` i ponowny eksport, a
„**Three.js**" oznacza kod TypeScript w `src/`.

## 3. Problemy wspólne

### KRYTYCZNE

**G-01. NAPRAWIONE. Rozmiar kapsuł i kul kolizyjnych czytany jako połowa właściwego**
- Lokalizacja: `src/flight/glb.ts:178` (`colliderPrimitives`), `src/flight/damage/primitive.ts:24`; węzły
  `COL_Fuselage_capsule`, `COL_Nose_sphere`, `COL_Prop_*_sphere`.
- Przyczyna: skrypty eksportu zapisują promień i długość odcinka, zgodnie z konwencją USF
  (`vendor/usf/packages/physics/src/components/components.ts:29`). Kod uszkodzeń traktuje te liczby jako
  średnicę i długość całkowitą.
- Konsekwencje: kadłub D.VII ma w fizyce Ø 0,66 × 4,90 m zamiast 1,32 × 6,22 m, a Łosia Ø 1,02 × 10,44 m
  zamiast 2,04 × 12,48 m. Kontakt następuje za późno. Pomiar po katastrofie:

| Samolot, scenariusz | Najniższy punkt kadłuba: przed | Po naprawie | Kadłub pod ziemią: przed | Po naprawie |
|---|---|---|---|---|
| Albatros, przyziemienie 6 m/s | −3,17 m | +0,17 m | 72 % | 0 % |
| Albatros, 3 punkty 8 m/s | −3,28 m | 0,00 m | 73 % | 0 % |
| D.VII, przyziemienie 6 m/s | −0,49 m | 0,00 m | 20 % | 0 % |
| D.VII, 3 punkty 8 m/s | −0,43 m | 0,00 m | 31 % | 0 % |
| Łoś, przyziemienie 4,5 m/s | −0,76 m | −0,04 m | 29 % | 0 % |
| Łoś, 3 punkty 8 m/s | −0,85 m | −0,04 m | 28 % | 0 % |

  „Pod ziemią" = udział wierzchołków siatki kadłuba głębiej niż 5 cm. Kolumna „po naprawie" to łączny wynik
  G-01–G-04. Łoś na trzy punkty był przed naprawą badany ze schowanym podwoziem (błąd scenariusza), a po niej
  z wypuszczonym, więc w tym wierszu porównanie jest przybliżone.
- Naprawa (**Three.js**): `fullSize` w `src/flight/glb.ts` przelicza rozmiar w jednym miejscu. Test
  `primitive.test.ts` porównuje bryły z siatkami `COL_*` każdego samolotu. Mocowania części liczone są teraz
  od osi kadłuba, bo pełna średnica zbliżyłaby je w ogonie do środka statecznika i osłabiła go.

**G-02. NAPRAWIONE. Za duża koperta kolizyjna `COL_Hull`**
- Lokalizacja: `build_hull` w `tools/aircraft/albatros_b2/build.py:344`, `pzl_los/build.py:349`,
  `bristol_f2b/build.py:351`.
- Przyczyna: skrypt skaluje uproszczoną bryłę od środka, aż obejmie wszystkie punkty. E.V i D.VII mają już
  poprawioną metodę (dodawanie najdalszych wierzchołków).
- Konsekwencje: rozpiętość koperty 14,91 m zamiast 12,80 (Albatros), 22,37 zamiast 17,93 (Łoś), 35,24
  zamiast 11,97 (Bristol). Program odrzuca taką bryłę z ostrzeżeniem w konsoli i używa zastępczych narożników
  brył części, które dziedziczą błąd G-01.
- Naprawa (**Blender**): metoda z D.VII w trzech skryptach i ponowny eksport. Rozpiętości: 12,80, 17,93 i
  11,97 m. Każdy `validate.mjs` sprawdza teraz, czy koperta nie wystaje poza model; stare pliki odrzuca.
  Geometria widoczna i tekstury są bajt w bajt takie same.

**G-03. NAPRAWIONE. Kadłub po oderwaniu nosa wbija się pionowo w ziemię**
- Lokalizacja: `src/flight/elements/hull-contact.ts`, `src/flight/damage/damaged-airframe.ts`.
- Przyczyna: częściowo G-01. Druga przyczyna: koperta opina cały samolot, więc na samym kadłubie ma mało
  punktów. Kadłub Albatrosa po utracie części opierał się na 5 punktach, wszystkich w środku długości.
- Konsekwencje: wrak wygląda jak wbity słup, a końcowy stan katastrofy jest niewiarygodny.
- Naprawa (**Three.js**): po pierwszym pęknięciu każda pozostała część dotyka ziemi skrajnymi punktami tego,
  co widać, tak jak szczątki. Test `wreck-rest.test.ts` nie dopuszcza kadłuba głębiej niż 0,1 m.

**G-22. NAPRAWIONE. Przy schowanym podwoziu samolot ślizga się na kołach, których nie ma**
- Lokalizacja: `src/flight/model.ts`, punkty `COL_Hull`. Dotyczyło FA-50, a po naprawie G-02 także Łosia.
- Przyczyna: koperta jest zbudowana na modelu z wypuszczonym podwoziem.
- Konsekwencje: przy lądowaniu na brzuchu spód Łosia wisiał 1,28 m, a FA-50 0,94 m nad ziemią.
- Naprawa (**Three.js**): osobny zestaw punktów bez kół i goleni (`hullGearUp`), używany, dopóki podwozie nie
  jest zablokowane na dole. Test `gear-up-hull.test.ts`.

### WYSOKIE

**G-04. NAPRAWIONE. Kula nosa obejmuje śmigło**
- Lokalizacja: `COL_Nose_sphere` w D.VII (promień 1,41 m), Albatrosie (1,49 m) i Bristolu (1,42 m). E.V ma
  poprawne 0,58 m.
- Przyczyna: przy dopasowaniu kuli wliczono łopaty śmigła.
- Konsekwencje: po naprawie G-01 nos zahaczałby o ziemię i przeszkody ponad metr za wcześnie.
- Naprawa (**Blender**): `COL_Nose_box` obejmuje tylko silnik i osłony. Śmigła Łosia mają `COL_Prop_n_box`.

**G-05. Zbyt łagodne zderzenie czołowe z budynkiem: częściowo naprawione**
- Lokalizacja: `src/flight/obstacles/collide.ts`, `src/flight/damage/break.ts`.
- Przyczyna: **potwierdzona**. W jednym kroku pęka jedna część. Śmigło pęka pierwsze, a kadłub za nim
  zatrzymuje samolot w tym samym kroku, czego nikt już nie sprawdzał.
- Naprawione: kontrola katastrofy widzi teraz obciążenie kadłuba po pęknięciu. Uderzenie w budynek na wprost
  daje `crashed` we wszystkich trzech samolotach (Albatros miał wcześniej „flying").
- Naprawione (**Three.js**, `strength.ts`, `system.ts`): mocowania silników, gondole i mocowania podwozia
  mają wytrzymałość osobno dla każdej osi, więc zapas na twarde lądowanie nie chroni ich przy uderzeniu od
  przodu. Część, która przejęła uderzenie po utraconej, pęka na końcu tego samego kroku. Dołożono warunek
  projektowy: lądowanie na trzy punkty.
- Wynik przy prędkości przelotowej: D.VII i Albatros tracą śmigło i silnik (wcześniej samo śmigło), Łoś obie
  gondole ze śmigłami i podwoziem, 8 części (wcześniej jedno śmigło).
- Skrzydła i usterzenie celowo mają jedną wytrzymałość dla wszystkich kierunków. Z osobnymi osiami D.VII
  gubił skrzydło przy 4 g i w koronie drzewa, bo model nie ma danych o ich sztywności w cięciwie.
- Pozostaje: kadłub się nie zgniata, a skrzydła po czołowym uderzeniu zostają na miejscu.
- Sprawdzone i odrzucone: ponowne łamanie w tym samym kroku. Rozbijało całą konstrukcję w 1/60 s i
  przepuszczało kadłub przez ścianę grubości 0,3 m.
- Dalsze rozwiązanie (**Three.js**): pochłanianie energii zgniotem zależne od konstrukcji (razem z G-15 i
  G-08).

**G-06. Brak zderzeń dwóch samolotów**
- Lokalizacja: cały system; scena zawiera jeden samolot (`src/scene.ts`).
- Przyczyna: jawnie poza zakresem `docs/superpowers/specs/2026-12-13-damage-model-design.md`.
- Konsekwencje: scenariusz 9 i katastrofa typu 5 są niewykonalne.
- Rozwiązanie (**Three.js**): dopiero gdy pojawi się drugi samolot. Bryły części już się do tego nadają.

**G-07. Brak efektów wizualnych katastrofy**
- Lokalizacja: `src/`: nie ma dymu, ognia, iskier, pyłu, śladów uderzenia ani wycieku oleju.
- Przyczyna: poza zakresem specyfikacji.
- Konsekwencje: katastrofa to same odpadające bryły, bez sygnału o jej sile.
- Rozwiązanie (**Three.js**): jeden własny system cząstek na `InstancedMesh` ze stałą pulą. Pył zależny od
  energii uderzenia, iskry tylko przy metalu, ogień tylko przy zniszczonym zbiorniku i źródle zapłonu.

**G-08. Brak uszkodzeń częściowych i odkształceń**
- Lokalizacja: `src/flight/damage/`: część jest cała albo jej nie ma.
- Przyczyna: poza zakresem specyfikacji.
- Konsekwencje: nie można osobno uszkodzić lotki, steru wysokości, steru kierunku, koła, osłony silnika,
  rozpórki ani cięgna. Skrzydło odpada zawsze w całości.
- Rozwiązanie: **Three.js** – stan 0–1 dla części i mniejsze części; **Blender** – podział skrzydła przy
  rozpórce, siatki przełomów i odsłoniętej konstrukcji.

**G-09. Rozpórki i cięgna wiszą w powietrzu po stracie skrzydeł**
- Lokalizacja: węzły `Strut_*`, `Wires_*`, `Cabane_*`; przypisanie w `src/flight/damage/part-meshes.ts`.
- Przyczyna: węzły nie należą do żadnej części, więc zostają przy kadłubie. Potwierdzone listą węzłów dla
  D.VII i Albatrosa.
- Konsekwencje: po odpadnięciu skrzydeł w powietrzu zostaje ich szkielet. Strata jednego płata nie osłabia
  drugiego, choć w dwupłacie oba tworzą jedną kratownicę.
- Rozwiązanie: **Three.js** – przypisać rozpórki do płata i powiązać nośność płatów; **Blender** – rozdzielić
  siatki cięgien na lewe i prawe tam, gdzie są wspólne.

**G-10. Brak map normalnych, szorstkości i metaliczności**
- Lokalizacja: wszystkie 25–31 materiałów w każdym modelu.
- Przyczyna: skrypty zapisują tylko kolor i stałe współczynniki.
- Konsekwencje: płótno, sklejka i blacha różnią się prawie tylko kolorem. Brak żeber, taśm, nitów, zużycia,
  oleju i sadzy; z bliska modele wyglądają jak plastikowe.
- Rozwiązanie (**Blender**): wypalić wspólny atlas normal + ORM na samolot, osobno dla płótna, drewna i
  metalu. Dodać UV: 92–202 fragmenty najwyższego poziomu szczegółowości ich nie mają.

**G-11. LOD-y istnieją, ale nie są używane**
- Lokalizacja: `renderer.tsx` każdego samolotu, wywołanie `showLod(model.scene, 0)`.
- Przyczyna: brak przełączania według odległości.
- Konsekwencje: zawsze 58–115 tys. trójkątów i 145–292 wywołań rysowania, także dla szczątków. LOD2 ma
  6–11 tys. trójkątów.
- Rozwiązanie (**Three.js**): wybierać poziom według rozmiaru na ekranie, a dla szczątków używać LOD1.

### ŚREDNIE

| ID, nazwa | Lokalizacja | Przyczyna | Konsekwencje | Rozwiązanie | Gdzie |
|---|---|---|---|---|---|
| G-12 Brak ciągłego wykrywania kolizji z przeszkodami | `src/flight/obstacles/field.ts` | Test raz na krok, 60 Hz | D.VII przy 110 m/s w 1 z 3 prób po naprawie (wcześniej 1 z 6) minął skrzydłem pień o promieniu 0,2 m bez szkody. Ścian i budynków nie przeszedł nikt: 36 prób po każdej naprawie, 144 przed. Łoś przy 110 m/s w jednej próbie zatrzymał się na ścianie 0,3 m po utracie 13 części, ze środkiem masy tuż za jej licem. Albatrosa nie badano | Test odcinka ruchu brył dla szybkich części | Three.js |
| G-13 Za dużo wywołań rysowania | Wszystkie modele, LOD0 | Osobny obiekt na każdy detal i materiał | 145–292 wywołań na samolot, plus cienie | Scalić nieruchome siatki o tym samym materiale; atlas | Blender |
| G-14 Martwe pivoty | `Wheel_*`, `Gear_Axle`, `Tail_Skid`, wskazówki, drążki | `src/aircraft/animate.ts` ich nie obsługuje | Koła się nie toczą, oś nie ugina, zegary stoją | Dodać obsługę w `animate.ts` | Three.js |
| G-15 Ta sama strefa zgniotu dla drewna i metalu | `src/flight/elements/hull-contact.ts:44` | Jedna stała 0,1 m | Rozpad Łosia za mało różni się od dwupłatów | Wartość z danych samolotu | Three.js |
| G-16 Wrak rozebrany do gołego kadłuba | `src/flight/damage/break.ts` | Po pierwszym pęknięciu kolejne kontakty odrywają prawie wszystko | Cięższe wypadki kończą się podobnie, inna jest głównie kolejność | Po naprawie kolizji lepiej: D.VII po przyziemieniu 6 m/s traci 4 części zamiast 8, Albatros 4 zamiast 11. Łoś przy 4,5 m/s traci od razu obie golenie i śmigła, a resztę dopiero przy kolejnym uderzeniu. Od wprowadzenia kierunków kolejne uderzenia odrywają więcej: Albatros po 4,5 m/s traci w sumie 11 części zamiast 7. Reszta: G-08 | Three.js |
| G-17 Zdegenerowane i zdublowane trójkąty | Lista przy samolotach | Skrypty zostawiają zerowe ścianki na końcach brył | Zbędne dane, możliwe błędy cieniowania | Scalanie wierzchołków i usuwanie zerowych ścianek przed eksportem | Blender |

### NISKIE

| ID, nazwa | Lokalizacja | Przyczyna | Konsekwencje | Rozwiązanie | Gdzie |
|---|---|---|---|---|---|
| G-18 Tekstury PNG bez kompresji GPU | Wszystkie modele | Eksport PNG | 17–33 MB pamięci na samolot | KTX2 tylko, jeśli pamięć okaże się problemem: wymaga dekodera | Blender |
| G-19 Normalne przeciwne do nawinięcia w LOD2 | 128–223 trójkąty na model | Upraszczanie siatki | Dziś niewidoczne (G-11), potem możliwe ciemne plamy | Przeliczyć normalne po uproszczeniu | Blender |
| G-20 Niewidoczne szczątki nóg | `Leg_0–2` w D.VII i Albatrosie | Część fizyczna bez siatki | Zajmują miejsce w limicie 12 szczątków | Połączyć z `Gear` | Three.js |
| G-21 Brak `dispose` dysku śmigła | `src/aircraft/prop-disc.ts` | Zasób tworzony w kodzie | Możliwy mały wyciek przy zmianie samolotu, **niezweryfikowany** | Zwalniać przy odmontowaniu | Three.js |

## 4. Fokker E.V (`fokker_ev_stec`)

Model: polski egzemplarz „001", Stefan Stec.

1. **Ogólnie:** dobry model statyczny, funkcjonalnie tylko eksponat.
2. **Historia: dobra.** Jednopłat z grubym, wolnonośnym płatem krytym sklejką, bez cięgien; silnik rotacyjny.
   Nie jest pomylony z D.VII ani Dr.I.
3. **Proporcje: bardzo dobre.** Rozpiętość 8,40 m (źródła 8,34), długość 5,86 (5,86), wysokość 2,63 (2,6;
   jedno źródło 2,82), powierzchnia 10,31 m² (10,7; jedno źródło 11,7).
4. **Geometria: dobra.** Skala 1:1 w metrach, brak przeskalowanych węzłów i niezastosowanych modyfikatorów.
5. **Topologia: średnia.** 58 tys. trójkątów; 806 zdegenerowanych, w tym 552 w `Cockpit_Coaming`.
6. **Materiały: średnie.** 28 materiałów, rozdział na drewno, płótno, metal i gumę; bez map PBR.
7. **Tekstury: średnie.** Ostre oznaczenia i kamuflaż 1024²; brak zużycia.
8. **Animacja: przygotowana, nie działa.** Poprawne pivoty lotek, sterów, śmigła i kół.
9. **Kolizje: przygotowane, nie działają.** Koperta 8,40 m jest poprawna, ale nic jej nie używa.
10. **Uszkodzenia:** brak. 11. **Destrukcja:** brak.
12. **Three.js:** ładuje się poprawnie; program pokazuje „no flight data for fokker_ev_stec yet".
13. **Wydajność:** 4,4 MB, 145 wywołań rysowania, 28,7 MB tekstur.
14. **Najważniejsze błędy:**

**EV-01 · KRYTYCZNY · Brak danych lotu**
- Lokalizacja: `src/aircraft/flight-data.ts`, brak `flight.ts` samolotu.
- Przyczyna: nigdy nie powstały.
- Konsekwencje: samolot wisi nieruchomo na 1000 m, bez fizyki, kolizji, uszkodzeń i animacji.
- Rozwiązanie (**Three.js**): opracować dane lotu. Masy 405/605 kg są ze źródeł, ale rozkład masy i środek
  ciężkości (44,5 % cięciwy) to założenia.

| ID, klasa, nazwa | Lokalizacja | Przyczyna | Konsekwencje | Rozwiązanie | Gdzie |
|---|---|---|---|---|---|
| EV-02 ŚREDNI Malowanie niezgodne ze zdjęciem „001" | Kadłub, ster, `Wheel_Main_*` | Decyzja właściciela (README) | Na zdjęciu: szachownica na sterze, brak dużego emblematu na boku, koła zakryte. W modelu: ster biało-czerwony, emblemat, odkryte szprychy | Potwierdzić, który okres przedstawia model, albo dodać wariant ze zdjęcia | Blender |
| EV-03 ŚREDNI Zerowe trójkąty | `Cockpit_Coaming` 552, `Cowl_Drain` 44, dźwignie 36 | G-17 | Zbędne dane | Czyszczenie siatki | Blender |

15. **Poprawki:** EV-01, następnie scenariusze 1–14, potem G-10.

**Wymaga weryfikacji:** wyposażenie kabiny, wychylenia sterów, skok osi podwozia, kolory steru.

## 5. Fokker D.VII (`fokker_d7`)

Model: 22.04.

1. **Ogólnie:** najbardziej kompletny samolot w projekcie.
2. **Historia: dobra.** Płat dolny krótszy (7,00 m), rozpórki N, trójnogi baldachimu, brak cięgien
   międzypłatowych, chłodnica czołowa, odciążone lotki tylko na górnym płacie. Zgodne z planem z 1975 r.
3. **Proporcje: dobre.** Długość 6,99 m (6,95), rozpiętość 8,90 (8,9), wysokość 2,78 (2,75). Powierzchnia
   21,90 m² wobec 20,5 (+6,8 %); jedno źródło podaje 21,5.
4. **Geometria: dobra.** 5. **Topologia: średnia:** 61 tys. trójkątów, 728 zdegenerowanych.
6. **Materiały: średnie.** 7. **Tekstury: średnie:** kamuflaż romboidalny uproszczony, bez taśm żeber.
8. **Animacja: dobra.** Działają stery i śmigło; żaluzje chłodnicy, koła i zegary stoją.
9. **Kolizje: dobre** po naprawie G-01 i G-04. Pozostaje G-12.
10. **Uszkodzenia: częściowe.** Utrata części zmienia ciąg, siłę nośną, sterowanie i środek ciężkości.
11. **Destrukcja: częściowa.** Kolejność rozpadu zależy od uderzenia, a wrak leży na powierzchni. Brak odkształceń.
12. **Three.js: dobra.** 13. **Wydajność: średnia:** 5,9 MB, 225 wywołań, 32,7 MB tekstur.
14. **Najważniejsze błędy:** G-09, G-05 oraz:

| ID, klasa, nazwa | Lokalizacja | Przyczyna | Konsekwencje | Rozwiązanie | Gdzie |
|---|---|---|---|---|---|
| D7-01 ŚREDNI Powierzchnia nośna +6,8 % | Oba płaty | Obrys wzięty z planu, inny niż dane tabelaryczne | Nieco za mała prędkość przeciągnięcia | Ustalić sposób liczenia powierzchni w źródle; nie zwężać płata bez dowodu | Blender |
| D7-02 ŚREDNI Osłony i wydech nie odpadają z silnikiem | `Cowl_Side_*`, `Cowl_Top`, `Exhaust`, `Engine_Magnetos` | Węzły przypisane do kadłuba | Po stracie silnika zostaje pusta osłona z iskrownikami | Przypisać do `Nose` | Three.js |
| D7-03 NISKI Zerowe i zdublowane trójkąty | `Engine_Valve_Gear` 216, koła po 84, `Headrest` 52, `Engine_Magnetos` 28 zdublowanych | G-17 | Zbędne dane | Czyszczenie siatki | Blender |

15. **Poprawki:** G-09, D7-02, G-11, G-10.

**Wymaga weryfikacji:** wersja silnika (przyjęto Mercedes D.IIIa), strona wydechu, żaluzje chłodnicy.

## 6. Albatros

### 6.1. Albatros D.II: brak modelu

**AL-01 · KRYTYCZNY · W projekcie nie ma Albatrosa D.II**
- Lokalizacja: `public/models/`, `tools/aircraft/`: istnieje tylko `albatros_b2`.
- Przyczyna: zbudowano B.IIa „Ada" 1302/15.
- Konsekwencje: nie można ocenić półskorupowego kadłuba, obniżonego górnego płata, silnika Mercedes D.III
  160 KM ani karabinów. Ocena wynosi 0 z powodu braku obiektu.
- Rozwiązanie (**Blender**, potem **Three.js**): zbudować od zera z dokumentacji D.II. **Nie przerabiać
  B.II**: rozpiętość 8,5 zamiast 12,80 m, około 24 zamiast 43 m².

### 6.2. Albatros B.II (`albatros_b2`), zbadany zastępczo

1. **Ogólnie:** ładny model, najsłabsze zachowanie w wypadkach spośród trzech latających.
2. **Historia: dobra.** Dwie kabiny, odkryty silnik, chłodnica pod płatem, dwie pary rozpórek na stronę.
3. **Proporcje: dobre z zastrzeżeniem.** Rozpiętość 12,80 m, długość 7,66 (7,63), wysokość 3,25 (3,15),
   powierzchnia 43,10 m² wobec 40,12 (+7,4 %).
4. **Geometria: dobra.** 5. **Topologia: dobra:** najmniej zerowych trójkątów z piątki (91), ale 44
   odwrócone normalne w `Cockpit_Structure`.
6. **Materiały: średnie.** 7. **Tekstury: średnie:** słoje drewna słabo widoczne pod kamuflażem.
8. **Animacja: dobra.** 9. **Kolizje: dobre** po naprawie G-01, G-02 i G-04.
10. **Uszkodzenia: częściowe.** 11. **Destrukcja: częściowa:** wrak leży
    poprawnie, podwozie pęka pierwsze. Brak odkształceń.
12. **Three.js: dobra.**
13. **Wydajność: średnia:** 4,4 MB, 186 wywołań, 27,3 MB tekstur.
14. **Najważniejsze błędy:** G-05, G-09 oraz:

**AL-02 · NAPRAWIONE · Silnik odpada, zanim ustąpi podwozie**
- Lokalizacja: część `Nose` (silnik 262 kg), `src/flight/damage/strength.ts`.
- Przyczyna: warunek lądowania liczył tylko siłę podwozia, a pomijał siłę nośną skrzydeł, która w chwili
  przyziemienia nadal działa (przy 3 m/s: 39,5 kN z podwozia i 19,8 kN ze skrzydeł).
- Konsekwencje: przyziemienie na koła 3,5 m/s odrywało silnik i śmigło w 0,02 s, a podwozie zostawało całe.
- Naprawa (**Three.js**): warunek lądowania obejmuje siły powietrzne przy opadaniu projektowym, a konstrukcja
  za podwoziem ma zapas 1,15 (współczynnik okuć z CS 23.625; dla samolotów z epoki to założenie). Bez progów
  prędkości. Przyziemienie 3,5 m/s niczego nie łamie, przy 4,5–9 m/s pierwsze pęka podwozie, a silnik zostaje
  na miejscu przy samym uderzeniu.

| ID, klasa, nazwa | Lokalizacja | Przyczyna | Konsekwencje | Rozwiązanie | Gdzie |
|---|---|---|---|---|---|
| AL-03 ŚREDNI Szybko narastająca spirala bez sterowania | Dane lotu; środek ciężkości 44,6 % cięciwy | Prawdopodobnie tylne położenie środka ciężkości, przyjęte założeniem | Po 15 s przechył 27°, po 18 s 49°, w 24,5 s rozpad w powietrzu | Zweryfikować rozkład masy; spirala sama w sobie jest realna, sprawdzić jej tempo | Three.js |
| AL-04 ŚREDNI Powierzchnia +7,4 % | Oba płaty | Obrys z planu | Za duża siła nośna | Jak D7-01 | Blender |
| AL-05 NISKI Odwrócone normalne | `Cockpit_Structure`, 44 trójkąty | Skrypt kabiny | Możliwe ciemne plamy we wnętrzu | Przeliczyć normalne | Blender |

15. **Poprawki:** G-09, AL-03. Równolegle decyzja o budowie D.II.

## 7. PZL.37B Łoś (`pzl_los`)

1. **Ogólnie:** najbogatszy model; rozpad ma błędy właściwe tylko temu samolotowi.
2. **Historia: dobra.** Podwójne usterzenie pionowe, koła bliźniacze, komory bombowe w kadłubie i skrzydłach,
   silniki Pegasus, przeszklony nos, trzy stanowiska strzeleckie.
3. **Proporcje: dobre.** Rozpiętość 17,93 m, długość 12,85 (12,92), powierzchnia 52,0 m² (53,5), wysokość 4,22
   (4,25; część źródeł 5,1, prawdopodobnie w innym ustawieniu).
4. **Geometria: dobra.** 5. **Topologia: słaba:** 115 tys. trójkątów, 918 zdegenerowanych, 684 zdublowane,
   1344 krawędzie nierozmaitościowe.
6. **Materiały: słabe jak na metal:** brak linii blach i nitów, najbardziej widoczny brak w tym modelu.
7. **Tekstury: średnie:** góra z kamuflażem, spód jednolity.
8. **Animacja: dobra.** Działają stery, klapy, śmigła, podwozie z pokrywami. Sloty i drzwi bombowe stoją.
9. **Kolizje: dobre** po naprawie G-01, G-02 i G-22. 10. **Uszkodzenia: częściowe,** z niezależnymi silnikami.
11. **Destrukcja: częściowa.** 14 części przekracza limit 12 szczątków, więc najstarsze znikają.
12. **Three.js: dobra.** 13. **Wydajność: słaba:** 6,3 MB, 292 wywołania, 26,7 MB tekstur.
14. **Najważniejsze błędy:** G-10 oraz:

**LO-01 · NAPRAWIONE · Skrzydło odpada wcześniej niż goleń podwozia**
- Lokalizacja: `Wing_R` (129,7 kN) i goleń (186,6 kN), `src/flight/damage/strength.ts`.
- Przyczyna: jak AL-02. Goleń przekazuje obciążenie przez skrzydło, które liczono bez siły nośnej.
- Konsekwencje: przyziemienie 4,5 m/s odrywało całe skrzydło z gondolą w 0,02 s.
- Naprawa (**Three.js**): wspólna z AL-02. Skrzydło ma teraz 209,8 kN, a pierwsza pęka goleń.

**LO-02 · NAPRAWIONE · Stateczniki pionowe zawieszone na kadłubie**
- Lokalizacja: `StabV_L`, `StabV_R`, `src/flight/damage/parts.ts:82`.
- Przyczyna: częścią nadrzędną jest `Fuselage`, choć stateczniki stoją na końcach statecznika poziomego.
- Konsekwencje: po stracie `StabH` stateczniki zostawały w powietrzu. (Wcześniejsza uwaga, że odpadają
  pierwsze przy lądowaniu na trzy punkty, była błędna: scenariusz startował ze schowanym podwoziem.)
- Naprawa (**Three.js**): statecznik, który nie dotyka kadłuba, wisi na usterzeniu poziomym, którego dotyka.
  Odpada razem z nim. Reguła wynika z geometrii, więc nie zmienia F-35 ani FA-50.

| ID, klasa, nazwa | Lokalizacja | Przyczyna | Konsekwencje | Rozwiązanie | Gdzie |
|---|---|---|---|---|---|
| LO-03 ŚREDNI Część `Gear_L/R` zawiera tylko wloty gaźników | `Carb_Intake_L/R`, `part-meshes.ts` | Siatka goleni należy do `Leg_*`, a najbliższy wolny węzeł to wlot | „Oderwane podwozie" wygląda jak wlot powietrza, a środek tej części leży 0,8 m pod ziemią | Połączyć `Gear_*` z `Leg_*`, wloty przypisać do gondoli | Three.js |
| LO-04 ŚREDNI Zdublowane siatki śmigieł | `Prop_1/2_Mesh`: 294 zdublowane i 495 krawędzi nierozmaitościowych na śmigło | Nałożone kopie w skrypcie | Migotanie i zbędne trójkąty | Usunąć duplikaty | Blender |
| LO-05 ŚREDNI Limit 12 szczątków mniejszy od liczby części | `src/flight/damage/debris.ts` | Stała wspólna dla samolotów | Część wraku znika | Limit co najmniej równy liczbie części, dopiero potem usuwanie najdalszych | Three.js |
| LO-06 NISKI Odwrócone normalne | Kadłub 36, skrzydła 12–13, sloty po 2 | Skrypt | Możliwe plamy | Przeliczyć normalne | Blender |
| LO-07 NISKI Drzwi bombowe w skrzydłach bez ruchu | `Wing_Bomb_Cell_Doors_L/R` | Brak pivotów | Komór nie da się otworzyć | Rozdzielić drzwi i dodać osie | Blender |

15. **Poprawki:** LO-03, LO-05, potem G-10 i G-13.

**Wymaga weryfikacji:** rozpiętość usterzenia (przyjęto 6,0 m), wznios 5,5°, zwichrzenie 2°, położenie komór
bombowych, tarcze zegarów. Zbiorniki w modelu mieszczą 681 z 1246 l. Numer 72.193 jest przykładowy.

## 8. Bristol F.2B Fighter (`bristol_f2b`)

Model: 20.48 / H1279, Hispano-Suiza 300 KM.

1. **Ogólnie:** proporcje świetne, wykończenie najskromniejsze, funkcjonalnie eksponat.
2. **Historia: dobra.** Kadłub zawieszony między płatami, dwie pary rozpórek na stronę, stanowisko strzelca z
   obrotnicą, lotki na obu płatach. Użycie silników 300 KM w Polsce potwierdzone.
3. **Proporcje: bardzo dobre.** Rozpiętość 11,97 m (11,96), długość 7,72 (7,87 dla wersji Falcon), wysokość
   2,99 (2,97), powierzchnia 37,49 m² (37,6).
4. **Geometria: dobra.** 5. **Topologia: dobra:** 67 tys. trójkątów, 384 zdegenerowane, w tym koła po 82.
6. **Materiały: słabe:** płaskie kolory na skrzydłach i kadłubie. 7. **Tekstury: słabe:** tylko oznaczenia,
   zegary i drewno.
8. **Animacja: przygotowana, nie działa.** 9. **Kolizje: poprawione, nieużywane**
   (brak danych lotu, więc bez próby w locie).
10. **Uszkodzenia:** brak. 11. **Destrukcja:** brak.
12. **Three.js:** ładuje się; „no flight data for bristol_f2b yet".
13. **Wydajność:** 3,0 MB, 251 wywołań, 16,7 MB tekstur.
14. **Najważniejsze błędy:**

**BR-01 · KRYTYCZNY · Brak danych lotu**
- Lokalizacja, przyczyna, konsekwencje i rozwiązanie jak w EV-01 (**Three.js**). Środek ciężkości 40,5 % cięciwy wynika z rozkładu masy w modelu.

| ID, klasa, nazwa | Lokalizacja | Przyczyna | Konsekwencje | Rozwiązanie | Gdzie |
|---|---|---|---|---|---|
| BR-02 WYSOKI Płaskie materiały płótna | `Mat_Olive_Drab`, `Mat_Linen` | Brak tekstur poszycia | Najmniej realistyczny wygląd z piątki | Tekstura płótna z żebrami i taśmami, według planu z `reference/` | Blender |
| BR-03 ŚREDNI Nieruchoma obrotnica strzelca | Obrotnica i karabin Lewis | Brak obsługi w `animate.ts` | Stanowisko jest tylko dekoracją | Dodać obsługę, gdy strzelec będzie potrzebny | Three.js |
| BR-04 NISKI Krawędzie nierozmaitościowe | `Cockpit_Structure`, 122 | Stykające się bryły | Bez widocznego skutku | Rozdzielić bryły | Blender |

15. **Poprawki:** BR-01, scenariusze 1–14, BR-02.

**Wymaga weryfikacji:** wersja silnika tego egzemplarza, tożsamość zegarów, sterowanie statecznikiem,
podwójny Lewis, wyrzutniki bomb, kierunek obrotów śmigła.

## 9. Testy funkcjonalne

Stan po naprawie kolizji, kolejności i kierunków. Testy liczbowe, bez oceny obrazu. Dla **E.V i F.2B żadnego z 14 scenariuszy nie wykonano**: brak danych lotu.
Dla **D.II nie wykonano**: brak modelu.

| # | Scenariusz | D.VII | Albatros B.II | Łoś |
|---|---|---|---|---|
| 1 | Normalny lot, bez sterowania | Zaliczony: 30 s bez zmian | **Niezaliczony:** spirala, rozpad w 24,5 s | Zaliczony |
| 2 | Powierzchnie sterowe | Zaliczony | Zaliczony | Zaliczony; nagłe pełne ściągnięcie przy 345 km/h odrywa skrzydło po 0,45 s |
| 3 | Obrót śmigła | Zaliczony | Zaliczony | Zaliczony |
| 4 | Lądowanie, do 3 m/s | Zaliczony | Zaliczony, zapas 32 % | Zaliczony |
| 5 | Twarde lądowanie | Zaliczony: przy 4,5–9 m/s podwozie pęka pierwsze, wrak leży na ziemi; na trzy punkty do 4 m/s bez szkód | Zaliczony: jak D.VII | Zaliczony: pierwsza pęka goleń |
| 6 | Skrzydłem w ziemię | Częściowo: właściwe skrzydło pierwsze, potem prawie wszystko | Częściowo | Częściowo: przy 35° najpierw śmigło i gondola |
| 7 | Budynek | Częściowo: katastrofa, odpada śmigło i silnik, kadłub się nie zgniata | Częściowo: jak D.VII | Częściowo: katastrofa, odpadają obie gondole z podwoziem |
| 8 | Drzewo | Częściowo: G-12 | Zaliczony | Zaliczony |
| 9 | Inny samolot | Brak systemu | Brak systemu | Brak systemu |
| 10 | Uszkodzenie silnika | Częściowo: tylko pełna utrata | Częściowo | Częściowo |
| 11 | Uszkodzenie sterów | Częściowo: tylko całe usterzenie | Częściowo | Częściowo |
| 12 | Odpadnięcie skrzydła | Częściowo: fizyka działa, rozpórki wiszą | Częściowo | Zaliczony |
| 13 | Całkowita katastrofa | Częściowo: G-16 | Częściowo | Częściowo |
| 14 | Pozostawienie szczątków | Zaliczony | Zaliczony | Częściowo: część znika (LO-05), LO-03 |

Oderwane części i kadłub leżą na powierzchni. Większość szczątków zasypia w czasie próby.

### Rodzaje katastrof

| Rodzaj | Stan |
|---|---|
| Czołowe | Działa: odpadają śmigła i silniki; brak zgniotu kadłuba (G-05, G-08) |
| Skrzydłem w ziemię, bokiem | Działa, inna kolejność rozpadu |
| Przeszkoda | Działa |
| Dwa samoloty | Nie istnieje |
| Twarde lądowanie | Działa, podwozie pęka pierwsze |
| Duża prędkość | Działa; podobny stan końcowy |
| Upadek po utracie kontroli | Rozpad w powietrzu zaobserwowany (Albatros); upadku na ziemię nie testowano |

Rozpad zależy od miejsca, kierunku i siły uderzenia. Wcześniejsze uszkodzenia liczą się tylko przez brak
utraconych części.

## 10. Three.js i fizyka

- **Eksport GLB: poprawny.** Metry, zgodne osie, niepowtarzalne nazwy, jednostkowe normalne, brak skal.
- **Animacje:** GLB nie zawiera klipów, a ruch liczy kod z pivotów. To właściwe dla symulatora, więc
  `AnimationMixer` nie jest potrzebny.
- **Rapier lub cannon-es: nie zalecam.** Projekt ma własny solver kontaktu, łamanie części z sił i szczątki
  jako bryły sztywne. Wykryte błędy leżą w danych i ich odczycie, więc biblioteka by ich nie usunęła. Do
  rozważenia ponownie, gdy pojawi się wiele samolotów i zderzenia szczątków ze sobą.
- **Optymalizacja, w tej kolejności:** przełączanie LOD, scalanie siatek, pula cząstek. Instancing pojedynczego
  samolotu nic nie da; ma sens dla formacji i cząstek.
- **Modele uszkodzeń** (przełomy, wnętrze skrzydła, pogięte śmigło): nie istnieją w żadnym pliku.

## 11. Kolejność napraw

1. ~~Geometria kolizji: G-01–G-04.~~ **Zrobione**, razem z G-22.
2. ~~Powtórzyć scenariusze.~~ **Zrobione**, wyniki w rozdz. 9.
3. ~~Kolejność pękania: AL-02, LO-01, LO-02. Wytrzymałość zależna od kierunku (G-05).~~ **Zrobione.**
   Zostają: G-09, D7-02, LO-03, LO-05. Zgniot kadłuba z G-05 przechodzi do punktu 6 (G-08).
4. **Dane lotu** dla E.V i F.2B.
5. **Wygląd i wydajność:** G-11, G-10, BR-02, G-13, G-17.
6. **Nowe funkcje, wymagają zmiany specyfikacji:** G-07, G-08, G-06.
7. **Albatros D.II** jako osobny model.

## 12. Źródła

- Fokker E.V: [Wikipedia](https://www.wikipedia.org/wiki/Fokker_E.V),
  [Rise of Flight](https://riseofflight.com/store/aircraft/fokker-dviii/),
  [Aircraft Investigation](https://aircraftinvestigation.info/airplanes/Fokker_D.VIII.html)
- Fokker D.VII: [Wikipedia](https://wikipedia.com/wiki/Fokker_D7),
  [Aero-Web](https://www.aero-web.org/specs/fokker/fok-d7.htm),
  [History of War](https://www.historyofwar.org/articles/weapons_fokker_dVII.html)
- Albatros: [B.II, Wikipedia](https://en.wikipedia.org/wiki/Albatros_B.II),
  [D.II, History of War](https://www.historyofwar.org/articles/weapons_albatros_D_II.html),
  [Oeffag Va.53](https://wikipedia.com/wiki/Oeffag_Va.53)
- PZL.37: [Wikipedia](https://en.wikipedia.org/wiki/PZL.37_%C5%81o%C5%9B),
  [polot.net](https://polot.net/en/pzl-37-los-design-1936-7377)
- Bristol F.2B: [Wikipedia](https://www.wikipedia.com/wiki/Bristol_F.2),
  [Military Wiki](https://military-history.fandom.com/wiki/Bristol_F2B)
- Plany i zdjęcia: `tools/aircraft/<id>/reference/`; założenia modeli: `tools/aircraft/<id>/README.md`

Źródła internetowe to głównie opracowania wtórne. Oryginalnej dokumentacji fabrycznej nie było do dyspozycji.
