# Modulo classification

## Indice

1. [File del modulo](#file-del-modulo)
2. [Flusso di classificazione](#flusso-di-classificazione)
   - [Esempio di richiesta con una foto](#esempio-di-richiesta-con-una-foto)
3. [Occasione](#occasione)
4. [Stagione](#stagione)
5. [Stile](#stile)
6. [Esempi annotati da JSON](#esempi-annotati-da-json)
7. [Flag del comando](#flag-del-comando)
8. [Esecuzione e output JSON](#esecuzione-e-output-json)

## File del modulo

- [outfits.py](outfits.py) costruisce lo stato di ogni outfit, interroga il modello e restituisce le etichette con l'ID originale.
- [taxonomy.py](taxonomy.py) contiene le tre domande `choice` e le definizioni delle classi inviate al modello.
- [examples.py](examples.py) valida gli esempi annotati e recupera i metadati degli outfit tramite ID.
- [\_\_main\_\_.py](__main__.py) carica Polyvore, collega Jev al classificatore e salva i risultati in JSON.
- [\_\_init\_\_.py](__init__.py) espone `classify_outfits` e `OutfitClassification`.

## Flusso di classificazione

1. `classify_outfits` riceve un [FashionDataset](../data/README.md#formato-comune)
   e un [modello decisionale](../model/README.md#interfacce). Per ciascun
   outfit prepara `target_outfit` con titolo, descrizione e metadati dei
   capi nell'ordine del dataset.
2. Se passi esempi annotati da JSON, il modulo aggiunge a ogni domanda gli
   esempi del relativo campo e scarta da quella richiesta gli esempi
   riferiti all'outfit in esame. Se il dataset fornisce un lettore di immagini, aggiunge
   le foto disponibili in formato JPEG o PNG con il relativo ID capo.
   L'archivio viene aperto una volta per l'intera iterazione.
3. Il modulo fa **tre chiamate separate per outfit**, nell'ordine
   `occasion`, `season`, `style`. In ciascuna invia i dati dell'outfit,
   gli esempi del campo e una sola domanda di tipo `choice`, con le
   classi del campo come `criteria`. Per lo stile chiede il valore dominante.
4. Per ogni domanda il modulo controlla che la risposta contenga una
   scelta prevista dai criteri. L'opzione tecnica `unknown` diventa
   `None` in Python. Una risposta assente o con un valore fuori tassonomia
   genera un errore. L'iteratore emette il risultato solo quando sono
   disponibili tutte e tre le risposte dell'outfit.

### Esempio di richiesta con una foto

Nella richiesta per lo stile, `state` contiene i metadati e le foto
dell'outfit. `questions.style` contiene la domanda `choice` e le classi
tra cui Jev può scegliere. L'esempio abbrevia i metadati, il Base64
dell'immagine e l'elenco delle classi.

```json
{
  "model": "typesafe/jev-1.14",
  "state": [
    {"type": "text", "text": "{\"target_outfit\":{\"title\":\"Preppy Grunge\"}}"},
    {"type": "text", "text": "Photo of target garment 198418456"},
    {
      "type": "image_url",
      "image_url": {"url": "data:image/jpeg;base64,/9j/4AAQ..."}
    }
  ],
  "questions": {
    "style": {
      "type": "choice",
      "instructions": "Choose the dominant aesthetic of the target outfit.",
      "criteria": {
        "grunge": "Combat boots, distressed denim and informal layering.",
        "preppy": "Collegiate style, pleated skirts and loafers.",
        "unknown": "Insufficient evidence to identify a dominant style."
      }
    }
  }
}
```

Il classificatore legge la scelta in `response["answers"]["style"]["choice"]`.

## Occasione

| Classe | Quando usarla |
| --- | --- |
| `everyday` | Quotidianità, commissioni, uscita informale di giorno. |
| `work` | Ufficio, riunione o altro contesto professionale. |
| `date` | Appuntamento romantico, anche di giorno. |
| `party` | Compleanno, festa, serata in un locale o ricevimento cocktail. |
| `ceremony` | Laurea, battesimo o altra cerimonia. Vale anche quando il titolo dice solo «da cerimonia». |
| `wedding_guest` | Matrimonio con il ruolo di invitato indicato. |
| `formal_event` | Gala, ballo o cena formale. |
| `vacation` | Vacanza, spiaggia, resort o viaggio di piacere. |
| `sport` | Allenamento, palestra o altra attività sportiva. |

## Stagione

| Classe | Indizi da usare insieme al titolo o alla descrizione |
| --- | --- |
| `spring` | Strati leggeri, cardigan sottile, trench leggero. |
| `summer` | Lino leggero, sandali, capi ariosi, abbigliamento da spiaggia. |
| `autumn` | Maglieria media, stivaletti, giacche di mezza stagione. Normalizza anche `fall` in `autumn`. |
| `winter` | Cappotto pesante, piumino, maglieria spessa, guanti o stivali imbottiti. |

La domanda dà priorità ai riferimenti stagionali espliciti nel titolo o nella
descrizione. Un trench leggero da solo può suggerire più stagioni.

## Stile

| Classe | Indizi tipici nell'outfit |
| --- | --- |
| `casual` | Combinazioni informali e rilassate, come T-shirt, jeans e sneaker. |
| `classic` | Abbinamenti tradizionali, come blazer, camicia, pantaloni sartoriali e mocassini. |
| `minimalist` | Linee pulite, pochi dettagli e palette contenuta. |
| `romantic` | Pizzo, ruches, fiocchi, tessuti fluidi o un insieme di dettagli delicati. |
| `boho` | Silhouette fluide, ricami, frange, crochet o stampe paisley. |
| `preppy` | Riferimenti collegiali, come polo, maglioni a rombi, gonne a pieghe e mocassini. |
| `grunge` | Anfibi, denim vissuto, flanella e sovrapposizioni informali. |
| `streetwear` | Hoodie, capi oversize, cargo, sneaker e grafiche in un insieme di ispirazione urbana. |
| `sporty` | Dettagli ispirati allo sport, come tute, track jacket e capi tecnici. |
| `glamorous` | Effetto scenografico con paillettes, metallizzati o accessori vistosi. |

## Esempi annotati da JSON

Il file passato a `--examples` contiene un array. Ogni riga identifica
il campo da insegnare con `target`, l'ID Polyvore con `outfit_id` e la
classe che hai assegnato con `label`. Usa `null` per indicare un esempio
con etichetta sconosciuta.

```json
[
  {"target": "style", "outfit_id": "221571638", "label": "grunge"},
  {"target": "season", "outfit_id": "221571638", "label": null},
  {"target": "occasion", "outfit_id": "221571638", "label": null}
]
```

Il comando cerca gli ID in tutti gli split della variante scelta. Per gli
esempi usa il titolo, la descrizione e i metadati dei capi. Un outfit può
comparire una volta per ciascun campo.

Ogni riga può includere `image`, una foto o griglia JPEG o PNG in formato
data URL Base64, per esempio `data:image/jpeg;base64,...`. Jev riceve
l'immagine insieme agli esempi annotati del campo richiesto. Prima
dell'invio il programma riduce le immagini sopra i 1568 pixel per lato e
aggiunge un bordo bianco se un lato misura meno di 280 pixel, così ogni
griglia conserva tutti i capi. Con `--no-images` vengono usati solo i
metadati, anche per gli esempi.
Il file [examples.json](../examples.json) contiene 23 esempi con immagini,
uno per ciascuna classe delle tre tabelle. L'[anteprima degli outfit](../examples-preview.jpg)
raggruppa le griglie per occasione, stagione e stile.

## Flag del comando

| Flag | Valore predefinito | Cosa fa |
| --- | --- | --- |
| `--output FILE` | `classifications.json` | Indica dove salvare il JSON con le classificazioni. |
| `--examples FILE` | Nessun file | Carica gli esempi annotati dal JSON per il few-shot. |
| `--split SPLIT` | `all` | Seleziona gli outfit da classificare. Accetta `all`, `train`, `validation` o `test`. Con `all` classifica ogni ID una sola volta. |
| `--limit N` | Tutti gli outfit selezionati | Classifica al massimo i primi `N` outfit della selezione. Accetta un intero positivo. |
| `--variant VARIANTE` | `nondisjoint` | Seleziona la variante di Polyvore. Accetta `nondisjoint` o `disjoint`. |
| `--model ID` | `typesafe/jev-1.14` | Seleziona il modello decisionale da chiamare su OpenRouter. |
| `--no-images` | Disattivato, foto incluse quando disponibili | Usa solo i metadati testuali dell'outfit e dei capi. |
| `-h`, `--help` | Disattivato | Mostra l'aiuto del comando e termina. |

## Esecuzione e output JSON

Configura il token in [`.env`](../model/README.md#adattatore-openrouter)
e lancia il comando dalla root del progetto.

```text
python -m classification --examples examples.json --output classifications.json
```

Il comando stampa l'avanzamento nel terminale ogni 10 outfit completati,
per esempio `Classificati 10/50 outfit`.

Il file di output contiene un array, con un record per outfit. Il comando
lo scrive nella cartella indicata solo dopo aver completato tutte le
classificazioni. Un'esecuzione riuscita sostituisce il file di output se
esiste già.

```json
[
  {"outfit_id": "221571638", "occasion": null, "season": null, "style": "grunge"}
]
```

Da Python puoi iterare sui risultati come oggetti
`OutfitClassification(outfit_id, occasion, season, style)`.

```python
from contextlib import closing

from classification import classify_outfits
from data import load_dataset
from data.polyvore import PolyvoreNormalizer, PolyvoreSource
from model.openrouter import OpenRouterLDM

jev = OpenRouterLDM("typesafe/jev-1.14")
dataset = load_dataset(PolyvoreSource(split="validation"), PolyvoreNormalizer())

with closing(classify_outfits(dataset, jev)) as results:
    print(next(results, None))
```
