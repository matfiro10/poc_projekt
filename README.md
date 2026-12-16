# Skalowanie obrazu — porównanie metod

Aplikacja desktopowa (PySide6) do skalowania obrazów i porównywania jakości różnych metod powiększania/zmniejszania obrazu.

Pozwala:
- wczytać obraz z dysku,
- wybrać metodę skalowania (Nearest Neighbor, Bicubic, SRCNN),
- ustawić skalę (np. 2x, 4x) albo własny rozmiar w pikselach,
- porównać oryginał i wynik obok siebie,
- zapisać (wyeksportować) przeskalowany obraz.

## Wymagania

- Python 3.12+ (projekt używa m.in. `PySide6`, `numpy`, `opencv-python`, `onnxruntime`)
- Zależności z pliku `requirements.txt`

## Jak uruchomić aplikację (z kodu)

### 1. Instalacja zależności (PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Uruchomienie

```powershell
python .\main.py
```

> Uwaga: dla metody SRCNN muszą być dostępne modele ONNX w katalogu `src\models\onnx\` (`srcnn_x2.onnx`, `srcnn_x3.onnx`, `srcnn_x4.onnx`).

## Jak skompilować do EXE (PyInstaller, Windows)

Poniższa komenda buduje aplikację do jednego pliku `.exe`, dołącza ikonę oraz modele ONNX i ikony używane przez aplikację.

Uruchom w PowerShell w katalogu projektu (z aktywnym venv):

```powershell
python -m PyInstaller --noconfirm --clean --onefile --windowed --name ImageRescalerBenchmark --icon src\icons\app_icon.ico --add-data "src\models\onnx;src\models\onnx" --add-data "src\icons;src\icons" main.py
```

Po kompilacji plik znajdziesz w:

- `dist\ImageRescalerBenchmark.exe`

### Co robią najważniejsze opcje
- `--onefile` — buduje jeden plik EXE.
- `--windowed` — uruchamia bez konsoli.
- `--icon src\icons\app_icon.ico` — ustawia ikonę pliku EXE.
- `--add-data "src\models\onnx;src\models\onnx"` — dołącza modele ONNX (wymagane dla SRCNN).
- `--add-data "src\icons;src\icons"` — dołącza ikony używane w interfejsie (np. flaga języka).

Jeśli PyInstaller nie dołączy automatycznie zależności ONNX Runtime, można użyć wariantu:

```powershell
pyinstaller --noconfirm --clean --onefile --windowed --name SkalowanieObrazow --icon src\icons\app_icon.ico --add-data "src\models\onnx;src\models\onnx" --add-data "src\icons;src\icons" --collect-all onnxruntime main.py
```

## Obsługa aplikacji (przyciski i funkcje)

### Główne przyciski
- **Wczytaj obraz** — otwiera okno wyboru pliku i ładuje obraz do lewego panelu.
- **Skaluj** — wykonuje skalowanie wybraną metodą i pokazuje wynik w prawym panelu.
- **Dopasuj widok** — dopasowuje widok obrazu (oryginał i wynik) do rozmiaru okna.
- **Eksportuj** — zapisuje wynikowy obraz do pliku (np. PNG/JPG).
- **Resetuj** — czyści obrazy i przywraca ustawienia początkowe.
- **Przycisk flagi (PL/GB)** — przełącza język interfejsu (polski/angielski).

### Ustawienia skalowania
- **Metoda** — wybór algorytmu:
  - Najbliższy sąsiad
  - Dwusześcienna (Bicubic)
  - SRCNN (uczenie głębokie)
- **Skala** — predefiniowane skale: `1/4x`, `1/3x`, `1/2x`, `2x`, `3x`, `4x`.
- **Własny rozmiar (px)** — pozwala podać własną szerokość i wysokość wyniku.
  - Po zaznaczeniu tego pola ręczne pola szerokości/wysokości są aktywne, a lista skali jest wyłączona.

### Podgląd obrazów
- Lewy panel pokazuje obraz oryginalny.
- Prawy panel pokazuje obraz po skalowaniu.
- Widoki są zsynchronizowane (przesuwanie/zoom).

### Sterowanie myszą w podglądzie
- **Kółko myszy** — przybliżanie/oddalanie.
- **Przeciąganie lewym przyciskiem myszy** — przesuwanie obrazu.
- **Podwójne kliknięcie** — dopasowanie obrazu do widoku.

## Ograniczenia (ważne)

- Maksymalny rozmiar wejściowego obrazu: **100 MP**.
- Maksymalny rozmiar obrazu wynikowego: **150 MP**.
- **SRCNN** działa tylko dla skal **2x, 3x, 4x** i nie obsługuje trybu „własny rozmiar (px)”.

## Opis algorytmów skalowania (teoria)

Poniżej opisano teoretycznie 3 algorytmy użyte w projekcie: **Nearest Neighbor**, **Bicubic** oraz **SRCNN**.

### 1. Nearest Neighbor (najbliższy sąsiad)

#### Idea
Najprostsza metoda interpolacji obrazu. Dla każdego piksela w nowym (przeskalowanym) obrazie wybierana jest wartość **najbliższego piksela** z obrazu oryginalnego.

#### Jak działa (teoria)
1. Dla docelowego piksela wyznacza się jego pozycję w układzie obrazu źródłowego (na podstawie skali).
2. Współrzędne źródłowe są mapowane do najbliższego istniejącego piksela.
3. Kolor (lub jasność) tego piksela jest kopiowany do obrazu wynikowego.

#### Właściwości
- **Zalety:** bardzo szybka, prosta, nie tworzy nowych wartości pośrednich.
- **Wady:** przy powiększaniu daje efekt „schodków” (pikselizacja), przy zmniejszaniu może tracić detale.
- **Typowe zastosowanie:** grafika pikselowa, obrazy, gdzie ważne jest zachowanie ostrych krawędzi bez rozmycia.

### 2. Bicubic (interpolacja dwusześcienna)

#### Idea
Metoda interpolacji, która wyznacza wartość nowego piksela na podstawie **otoczenia 4x4 pikseli** (16 sąsiadów) w obrazie źródłowym, używając funkcji (jądra) sześciennego do nadania wag sąsiadom.

#### Jak działa (teoria)
1. Dla docelowej pozycji oblicza się odpowiadającą jej pozycję w obrazie źródłowym.
2. Wokół tej pozycji wybierane jest lokalne otoczenie pikseli (zwykle 4x4).
3. Każdemu sąsiadowi przypisywana jest waga zależna od jego odległości od punktu docelowego.
   - bliższe piksele mają większy wpływ,
   - dalsze mniejszy,
   - wagi wynikają z funkcji sześciennej (np. wariant Catmull-Rom).
4. Wartość wynikowa to **ważona suma** wartości sąsiadów.
5. Wynik jest ograniczany do dozwolonego zakresu (np. 0–255).

W praktyce skalowanie często wykonuje się osobno w poziomie i w pionie (interpolacja separowalna), co daje podobny efekt przy mniejszym koszcie obliczeń.

#### Właściwości
- **Zalety:** gładszy i bardziej naturalny wynik niż Nearest Neighbor, lepsze zachowanie przejść tonalnych.
- **Wady:** może powodować lekkie rozmycie oraz artefakty przy krawędziach (np. ringing/overshoot).
- **Typowe zastosowanie:** ogólne skalowanie zdjęć i grafik, gdy zależy nam na lepszej jakości niż NN.

### 3. SRCNN (Super-Resolution Convolutional Neural Network)

#### Idea
SRCNN to metoda super-rozdzielczości oparta na **sieci neuronowej** (uczenie głębokie). Zamiast samych reguł matematycznych interpolacji, model uczy się na przykładach, jak odtwarzać brakujące detale przy powiększaniu obrazu.

#### Jak działa (teoria)
1. Obraz wejściowy jest najpierw powiększany do rozmiaru docelowego metodą klasyczną (np. bicubic) — to daje bazowy, ale niedoskonały obraz.
2. Sieć SRCNN przyjmuje ten obraz (lub jego kanał jasności) i przetwarza go przez kolejne warstwy konwolucyjne.
3. Warstwy sieci uczą się:
   - wykrywać lokalne wzorce (krawędzie, tekstury),
   - przekształcać je na bardziej użyteczną reprezentację,
   - rekonstruować ostrzejsze i bardziej szczegółowe detale.
4. Wyjściem jest obraz o wyższej jakości (zwykle ostrzejszy niż po samym bicubic).

W wielu implementacjach (także w tym projekcie) dla obrazów kolorowych poprawiana jest głównie **jasność (kanał Y)**, a informacja o kolorze jest zachowywana z obrazu po interpolacji bazowej. Dzięki temu poprawa szczegółów jest widoczna, a obliczenia są prostsze.

#### Właściwości
- **Zalety:** zwykle lepsza jakość detali i krawędzi niż klasyczna interpolacja przy powiększaniu.
- **Wady:** większy koszt obliczeniowy, wymaga wytrenowanego modelu; działa tylko dla przewidzianych skal (w tym projekcie: 2x, 3x, 4x).
- **Typowe zastosowanie:** powiększanie obrazów (super-resolution), gdy liczy się jakość bardziej niż prostota i szybkość.
