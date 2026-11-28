# Modulo data

## Indice

1. [File del modulo](#file-del-modulo)
2. [Interfacce e flusso di caricamento](#interfacce-e-flusso-di-caricamento)
3. [Formato comune](#formato-comune)
4. [Esempio di output](#esempio-di-output)
5. [Adattatore Polyvore](#adattatore-polyvore)
6. [Interfaccia pubblica del modulo](#interfaccia-pubblica-del-modulo)
7. [Aggiungere un dataset](#aggiungere-un-dataset)

## File del modulo

| File | Compito |
| --- | --- |
| [contracts.py](contracts.py) | Definisce le interfacce della sorgente e del normalizzatore e coordina il caricamento. |
| [models.py](models.py) | Definisce il formato comune di dataset, outfit e capi. |
| [polyvore.py](polyvore.py) | Scarica e legge i file di Polyvore e li converte nel formato comune. |
| [\_\_init\_\_.py](__init__.py) | Espone le interfacce, i modelli e il punto di ingresso del modulo. |

## Interfacce e flusso di caricamento

`contracts.py` definisce il passaggio dai file di un dataset ai dati che il resto del progetto può usare.

1. La sorgente, definita da `DatasetSource`, rende disponibili i file in locale e li legge nel formato originale del dataset.
2. Il normalizzatore, definito da `DatasetNormalizer`, riceve i dati grezzi e li converte in un `FashionDataset`.

`load_dataset` coordina i due passaggi. Ogni dataset può avere file e campi diversi, mentre chi usa i dati a valle riceve sempre lo stesso tipo di risultato.

## Formato comune

`models.py` definisce tre modelli.

- **FashionDataset** raccoglie gli outfit, i capi indicizzati per ID e le informazioni sulla provenienza dei dati, come la sorgente e lo split. La variante e l'accesso alle immagini sono disponibili quando forniti dalla sorgente.
- **Outfit** conserva l'ID originale e l'elenco ordinato degli ID dei capi che lo compongono. Titolo e descrizione sono disponibili se presenti nei dati di partenza.
- **Garment** rappresenta un singolo capo con il suo ID originale e, quando presenti, titolo, descrizione e categoria. Se più outfit contengono lo stesso capo, puntano alla stessa voce nel dizionario dei capi.

## Esempio di output

Le tabelle mostrano un `FashionDataset` con dati fittizi. Il trattino indica un valore assente.

### Informazioni sul dataset

| Campo | Valore |
| --- | --- |
| Sorgente (`source`) | `polyvore` |
| Variante (`variant`) | `disjoint` |
| Split (`split`) | `validation` |
| Accesso alle immagini (`open_images`) | — |

### Lista degli outfit (`outfits`)

| ID (`id`) | Titolo (`title`) | Descrizione (`description`) | ID dei capi in ordine (`garment_ids`) |
| --- | --- | --- | --- |
| `1001` | Denim e blazer | — | `201`, `202` |
| `1002` | Jeans e maglione | — | `203`, `201` |

### Capi indicizzati per ID (`garments`)

| ID (`id`) | Titolo (`title`) | Descrizione (`description`) | Categoria (`category`) |
| --- | --- | --- | --- |
| `201` | Jeans blu | Jeans a gamba dritta | `bottoms` |
| `202` | Blazer nero | — | `outerwear` |
| `203` | Maglione ecrù | Maglione a coste in lana | `tops` |

Il capo `201` compare in entrambi gli outfit. Nel dizionario dei capi occupa una sola riga e si trova cercando il suo ID.

## Adattatore Polyvore

`polyvore.py` contiene la sorgente e il normalizzatore specifici per Polyvore.

### Download e lettura

`PolyvoreSource` controlla se lo split scelto e i suoi metadati sono già in locale. Scarica solo i file mancanti da una revisione fissa su Hugging Face. La cartella predefinita è `.datasets/polyvore/`. Quando i file richiesti sono già presenti, il caricamento funziona anche offline. [Polyvore su Hugging Face](https://huggingface.co/datasets/Stylique/Polyvore)

La sorgente legge uno split alla volta. Le varianti disponibili sono `nondisjoint` e `disjoint`, ciascuna con gli split `train`, `validation` e `test`. Per impostazione predefinita carica `train` della variante `nondisjoint`. I metadati dei capi e degli outfit sono condivisi tra gli split e vengono riutilizzati dai file locali.

### Normalizzazione

`PolyvoreNormalizer` abbina gli outfit e i capi ai rispettivi metadati tramite gli ID originali. Mantiene l'ordine dei capi in ogni outfit e crea una sola voce per ciascun capo dello split. Quando il titolo manca, usa il nome presente nel campo `url_name`, se disponibile. I campi testuali vuoti o assenti restano privi di valore.

### Immagini

Le immagini sono opzionali. Quando vengono richieste, la sorgente scarica un archivio ZIP di circa 2,5 GB. Il dataset normalizzato permette di leggere una foto alla volta direttamente dall'archivio usando l'ID del capo. Se la foto manca, la lettura restituisce un valore assente. [File del dataset](https://huggingface.co/datasets/Stylique/Polyvore/tree/main)

## Interfaccia pubblica del modulo

`__init__.py` rende accessibili dal pacchetto `data` i modelli comuni, le interfacce e la funzione di caricamento. Le implementazioni di Polyvore si trovano nel relativo sottomodulo.

## Aggiungere un dataset

Ogni nuovo dataset ha un proprio sottomodulo. La sua sorgente si occupa di ottenere e leggere i file. Il suo normalizzatore conosce i campi della sorgente e li traduce nei modelli comuni. Le due implementazioni condividono il formato dei dati grezzi e si integrano nello stesso flusso di caricamento.
