# Modulo viewer

## Indice

1. [Avvio](#avvio)
2. [Come funziona](#come-funziona)
3. [File del modulo](#file-del-modulo)

## Avvio

Dalla root del progetto esegui il comando.

```powershell
python -m viewer
```

Apri [Outfit classificati](http://127.0.0.1:8765/#classificazioni). La pagina
carica `classifications.json` dalla root quando è disponibile. Il selettore
accetta anche un altro file nel [formato di classification](../classification/README.md#esecuzione-e-output-json).
Puoi scorrere gli outfit o cercarne uno per ID.

## Come funziona

Il server indicizza gli split già scaricati in `.datasets/polyvore`. La
pagina legge dal JSON l'ID e le etichette di occasione, stagione e stile. Per
lo stesso ID il server recupera titolo e capi dai dati Polyvore e legge le
foto in `images.zip`. Sotto la galleria puoi aprire i record normalizzati
dell'outfit e dei singoli capi, con i metadati originali.
Se scarichi altri split mentre il server è attivo, riavvialo per indicizzarli.

## File del modulo

| File | Compito |
| --- | --- |
| [`__init__.py`](__init__.py) | Definisce il pacchetto Python. |
| [`__main__.py`](__main__.py) | Avvia il server locale e serve la pagina, gli outfit e le foto. |
| [`polyvore-esempio.html`](polyvore-esempio.html) | Contiene l'esempio Polyvore e il pannello per consultare gli outfit classificati. |
| [`polyvore-viewer.js`](polyvore-viewer.js) | Legge il JSON, gestisce navigazione e ricerca e mostra i capi dell'outfit corrente. |
