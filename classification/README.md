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
   outfit prepara `target_outfit` con `title`, `description` e `garments`.
   Ogni capo ha `id`, `title`, `description` e `category`, nell'ordine dei
   capi nell'outfit. I valori mancanti sono `null`.
2. Il modulo fa **tre chiamate separate per outfit**, nell'ordine
   `occasion`, `season`, `style`. Ogni richiesta ha una sola domanda con
   `type: "choice"`, il testo completo in `instructions` e le classi con le
   relative definizioni in `criteria`, inclusa `unknown`. Per lo stile
   chiede il valore dominante.
3. In ogni chiamata, `state` contiene `target_outfit` e, se ci sono esempi
   selezionati, `examples`. Con `--examples` il modulo seleziona quelli
   del campo richiesto ed esclude quelli dell'outfit in esame. Ogni esempio
   da JSON ha `outfit_id`, `outfit` (con la stessa struttura di
   `target_outfit`) e `labels` con la classe annotata per il campo
   (`unknown` se l'etichetta nel file è `null`). Con almeno un'immagine,
   `state` è un array che inizia con questi dati serializzati come stringa
   JSON in un blocco `text`. Seguono le griglie degli esempi e poi le foto
   disponibili dei capi dell'outfit, nell'ordine dei capi. Ogni immagine
   ha un blocco `text` con il relativo ID e un blocco `image_url` con un
   data URL JPEG o PNG in Base64. In assenza di immagini, `state` è
   direttamente un oggetto JSON. L'archivio delle foto dei capi viene
   aperto una volta per l'intera iterazione, se disponibile.
4. Per ogni domanda il modulo controlla che la risposta contenga una
   scelta prevista dai criteri. L'opzione tecnica `unknown` diventa
   `None` in Python. Una risposta assente o con un valore fuori tassonomia
   genera un errore. L'iteratore emette il risultato solo quando sono
   disponibili tutte e tre le risposte dell'outfit.

### Esempio di richiesta con una foto

L'esempio mostra il corpo del `POST` alla Decisions API per `style`,
con due capi, una foto del primo capo e un esempio annotato senza griglia.
I dati degli outfit sono illustrativi e il Base64 della foto è abbreviato.
L'adattatore invia anche gli header `Content-Type: application/json` e
`Authorization: Bearer <token>`.

```json
{
  "model": "typesafe/jev-1.14",
  "state": [
    {
      "type": "text",
      "text": "{\"target_outfit\": {\"title\": \"Preppy Grunge\", \"description\": \"Lace-up boots and a pleated skirt.\", \"garments\": [{\"id\": \"10\", \"title\": \"Combat boots\", \"description\": \"Black lace-up boots.\", \"category\": \"shoes\"}, {\"id\": \"20\", \"title\": \"Pleated skirt\", \"description\": null, \"category\": \"bottoms\"}]}, \"examples\": [{\"outfit_id\": \"2\", \"outfit\": {\"title\": \"Grunge Layers\", \"description\": null, \"garments\": [{\"id\": \"30\", \"title\": \"Flannel shirt\", \"description\": null, \"category\": \"tops\"}, {\"id\": \"40\", \"title\": \"Distressed jeans\", \"description\": null, \"category\": \"bottoms\"}]}, \"labels\": {\"style\": \"grunge\"}}]}"
    },
    {"type": "text", "text": "Photo of target garment 10"},
    {
      "type": "image_url",
      "image_url": {"url": "data:image/jpeg;base64,/9j/4AAQ..."}
    }
  ],
  "questions": {
    "style": {
      "type": "choice",
      "instructions": "Choose the dominant aesthetic of the target outfit using its title and the combination of garments. If several styles apply, choose the one best supported by the whole outfit. Choose unknown when evidence is insufficient.",
      "criteria": {
        "casual": "Relaxed, informal combinations such as a T-shirt, jeans and sneakers.",
        "classic": "Traditional combinations such as a blazer, shirt, tailored trousers and loafers.",
        "minimalist": "Clean lines, few details and a restrained color palette.",
        "romantic": "Lace, ruffles, bows, flowing fabrics or a combination of delicate details.",
        "boho": "Flowing silhouettes, embroidery, fringe, crochet or paisley.",
        "preppy": "Collegiate references such as polos, argyle knitwear, pleated skirts and loafers.",
        "grunge": "Combat boots, distressed denim, flannel and informal layering.",
        "streetwear": "An urban-inspired combination of hoodies, oversized pieces, cargo pants, sneakers or graphics.",
        "sporty": "Sports-inspired pieces such as tracksuits, track jackets or technical clothing.",
        "glamorous": "A showy look with sequins, metallic finishes or statement accessories.",
        "unknown": "The available evidence does not identify a dominant aesthetic."
      }
    }
  }
}
```

Se l'esempio annotato avesse una griglia, il blocco `text` con `Photo grid of
example outfit 2` e il relativo `image_url` comparirebbero subito dopo il
JSON iniziale, prima di `Photo of target garment 10`.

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
