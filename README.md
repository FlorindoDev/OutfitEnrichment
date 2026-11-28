# OutfitEnrichment

## Indice

1. [Ambiente virtuale](#ambiente-virtuale)
2. [Modulo data](data/README.md)
3. [Modulo model](model/README.md)
4. [Modulo classification](classification/README.md)
5. [Modulo viewer](viewer/README.md)
6. [Test](#test)

## Ambiente virtuale

Esegui i comandi dalla root del progetto con Python 3.10 o successivo.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### macOS e Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Test

```text
python -m unittest discover -s tests
```
