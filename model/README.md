# Modulo model

## Indice

1. [File del modulo](#file-del-modulo)
2. [Interfacce](#interfacce)
3. [Adattatore OpenRouter](#adattatore-openrouter)
4. [Esempio con Jev](#esempio-con-jev)

## File del modulo

| File | Compito |
| --- | --- |
| [contracts.py](contracts.py) | Definisce le operazioni disponibili per modelli generativi e decisionali, insieme ai tipi dello stato e delle domande decisionali. |
| [openrouter.py](openrouter.py) | Traduce una chiamata del modello decisionale in una richiesta HTTP verso OpenRouter. Gestisce autenticazione, serializzazione e controllo della risposta. |
| [\_\_init\_\_.py](__init__.py) | Rende importabili i contratti `LLM` e `LDM` direttamente da `model`. |

## Interfacce

- **LLM** espone `generate(prompt)`, che produce testo a partire da un prompt.
- **LDM** espone `decide(state, questions)`, che risponde a domande strutturate su uno stato condiviso. Le domande sono indicizzate per nome.

Entrambi i contratti espongono `model_name`. Un chiamante può dipendere dal
contratto e ricevere l'implementazione adatta quando avvia il programma.

## Adattatore OpenRouter

`OpenRouterLDM` riceve lo slug del modello al costruttore e lo invia nel campo
`model` di ogni richiesta. Dalla root del progetto legge la configurazione
in `.env`. Se il file manca, crea una copia di [`.env.example`](../.env.example).
Inserisci il token in `OPENROUTER_API_KEY`. La richiesta usa
`OPENROUTER_BASE_URL` con il suffisso `/alpha/decisions`.

Le variabili d'ambiente hanno precedenza sul file. La chiave passata al
costruttore ha precedenza su entrambe. Git ignora `.env`.

`decide` invia lo stato e le domande alla Decisions API e restituisce la
risposta completa, con le decisioni in `answers` e i dati di consumo in
`usage` quando presenti. Lo stato può contenere anche esempi few-shot e
immagini.

## Esempio con Jev

Dopo aver impostato `OPENROUTER_API_KEY` in `.env`, puoi inviare una
domanda a Jev dalla root del progetto.

```python
from model.openrouter import OpenRouterLDM

jev = OpenRouterLDM("typesafe/jev-1.14")
result = jev.decide(
    state={"title": "Preppy Grunge", "items": ["denim jacket", "lace-up boots"]},
    questions={
        "grunge": {"type": "noul", "instructions": "Is this outfit grunge?"},
    },
)
print(result["answers"]["grunge"])
```

Per classificare gli outfit con le tre domande `choice` del progetto, vedi il
[modulo classification](../classification/README.md).
