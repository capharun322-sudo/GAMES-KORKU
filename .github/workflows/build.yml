name: Windows EXE derle

on:
  push:
  workflow_dispatch:

jobs:
  build:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Paketleri kur
        run: |
          python -m pip install --upgrade pip wheel
          python -m pip install "setuptools==69.5.1" "panda3d==1.10.14" numpy scipy pillow

      - name: Oyun mantigi testi
        run: python tools/test_logic.py

      - name: EXE olustur
        run: python setup.py build_apps

      - name: Zip
        run: Compress-Archive -Path build/win_amd64/* -DestinationPath Malikane-Windows.zip

      - uses: actions/upload-artifact@v4
        with:
          name: Malikane-Windows
          path: Malikane-Windows.zip
