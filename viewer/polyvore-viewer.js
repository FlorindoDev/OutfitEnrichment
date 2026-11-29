(() => {
  const get = (id) => document.getElementById(id);
  const fileInput = get("classifications-file");
  const status = get("classified-status");
  const controls = get("classified-controls");
  const previous = get("classified-prev");
  const next = get("classified-next");
  const search = get("classified-search");
  const outfit = get("classified-outfit");
  const gallery = get("classified-garments");
  const records = get("classified-records");
  const fields = ["occasion", "season", "style"];
  let rows = [];
  let index = 0;
  let fileVersion = 0;
  let selectionVersion = 0;

  function garmentCard(garment) {
    const item = document.createElement("li");
    const figure = document.createElement("figure");
    const caption = document.createElement("figcaption");
    const title = document.createElement("strong");
    const meta = document.createElement("code");
    const placeholder = document.createElement("p");
    title.textContent = garment.title || `Capo ${garment.id}`;
    meta.textContent = [garment.category, garment.id].filter(Boolean).join(" · ");
    placeholder.className = "photo-unavailable";
    placeholder.textContent = "Foto assente";
    caption.append(title, meta);

    if (garment.image_url) {
      const image = document.createElement("img");
      image.alt = title.textContent;
      image.addEventListener("error", () => image.replaceWith(placeholder), {once: true});
      image.src = garment.image_url;
      figure.append(image);
    } else {
      figure.append(placeholder);
    }
    figure.append(caption);
    item.append(figure);
    return item;
  }

  function recordPanel(label, record) {
    const panel = document.createElement("details");
    const summary = document.createElement("summary");
    const body = document.createElement("div");
    const content = document.createElement("pre");
    panel.className = "data-panel";
    body.className = "extras";
    summary.textContent = label;
    content.textContent = JSON.stringify(record, null, 2);
    body.append(content);
    panel.append(summary, body);
    return panel;
  }

  async function show(position) {
    const row = rows[position];
    if (!row) return;
    index = position;
    const version = ++selectionVersion;
    previous.disabled = index === 0;
    next.disabled = index === rows.length - 1;
    search.elements.outfitId.value = row.outfit_id;
    get("classified-position").textContent = `${index + 1} di ${rows.length}`;
    get("classified-title").textContent = `Outfit ${row.outfit_id}`;
    get("classified-meta").textContent = "";
    get("classified-description").textContent = "";
    fields.forEach((field) => {
      get(`classified-${field}`).textContent = row[field] ?? "Sconosciuto";
    });
    gallery.replaceChildren();
    records.replaceChildren();
    outfit.hidden = false;
    status.textContent = "Caricamento dei capi…";
    try {
      const response = await fetch(`/api/outfits/${encodeURIComponent(row.outfit_id)}`);
      if (version !== selectionVersion) return;
      if (response.status === 404) {
        status.textContent = "Outfit assente dagli split Polyvore disponibili in locale.";
        return;
      }
      if (!response.ok) throw new Error();
      const {garments, ...record} = await response.json();
      if (version !== selectionVersion) return;
      get("classified-title").textContent = record.title || `Outfit ${record.id}`;
      get("classified-meta").textContent = `ID ${record.id} · ${garments.length} articoli`;
      get("classified-description").textContent = record.description || "";
      gallery.replaceChildren(...garments.map(garmentCard));
      records.replaceChildren(
        recordPanel("Record normalizzato dell’outfit", record),
        ...garments.map(({image_url, ...garment}) =>
          recordPanel(`Record del capo · ${garment.title || garment.id}`, garment)
        ),
      );
      status.textContent = "";
    } catch {
      if (version === selectionVersion) status.textContent = "Impossibile recuperare i capi.";
    }
  }

  async function load(read, errorMessage) {
    const version = ++fileVersion;
    try {
      const data = await read();
      if (version !== fileVersion) return;
      if (!Array.isArray(data) || !data.every((row) =>
        row && typeof row.outfit_id === "string" && /^\d+$/.test(row.outfit_id) &&
        fields.every((field) => row[field] === null || typeof row[field] === "string")
      )) throw new Error();
      ++selectionVersion;
      rows = data;
      controls.hidden = !rows.length;
      outfit.hidden = !rows.length;
      if (rows.length) {
        show(0);
      } else {
        status.textContent = "Il file non contiene outfit.";
      }
    } catch {
      if (version === fileVersion) status.textContent = errorMessage;
    }
  }

  if (location.protocol === "file:") {
    fileInput.disabled = true;
    status.textContent = "Avvia python -m viewer e apri la pagina all'indirizzo che compare nel terminale.";
    return;
  }

  fileInput.addEventListener("change", () => {
    const [file] = fileInput.files;
    if (file) {
      load(async () => JSON.parse(await file.text()), "Il file selezionato non contiene classificazioni valide.");
    }
    fileInput.value = "";
  });
  previous.addEventListener("click", () => show(index - 1));
  next.addEventListener("click", () => show(index + 1));
  search.addEventListener("submit", (event) => {
    event.preventDefault();
    const found = rows.findIndex((row) => row.outfit_id === search.elements.outfitId.value.trim());
    if (found >= 0) show(found);
    else status.textContent = "ID assente dal file di classificazione.";
  });
  load(async () => {
    const response = await fetch("/classifications.json", {cache: "no-store"});
    if (!response.ok) throw new Error();
    return response.json();
  }, "Scegli il file JSON con le classificazioni.");
})();
