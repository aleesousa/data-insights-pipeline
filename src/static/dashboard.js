const byId = (id) => document.getElementById(id);
const currency = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "USD" });
const number = new Intl.NumberFormat("pt-BR");
const date = new Intl.DateTimeFormat("pt-BR", { dateStyle: "medium", timeStyle: "medium" });
const categories = {
  electronics: "Eletrônicos",
  jewelery: "Joias",
  "men's clothing": "Moda masculina",
  "women's clothing": "Moda feminina",
};
const categoryLabel = (name) => Object.hasOwn(categories, name) ? categories[name] : name;
let catalog = [];
let reportRequest = 0;

function element(tag, content = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = content;
  node.className = className;
  return node;
}

function status(id, message, error = false) {
  const node = byId(id);
  node.textContent = message;
  node.classList.toggle("error", error);
}

async function request(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : "Falha ao acessar o painel.");
  }
  return response;
}

function productCard(product) {
  const card = element("article", "", "card");
  const photo = element("div", "", "photo");
  const imageUrl = URL.canParse(product.image) ? new URL(product.image) : null;
  const fallback = () => photo.replaceChildren(element("span", "Imagem indisponível"));
  if (imageUrl?.protocol === "https:") {
    const image = element("img");
    image.alt = "";
    image.loading = "lazy";
    image.referrerPolicy = "no-referrer";
    image.addEventListener("error", fallback, { once: true });
    image.src = imageUrl.href;
    photo.append(image);
  } else {
    fallback();
  }

  const content = element("div", "", "card-body");
  const footer = element("div", "", "card-footer");
  const rating = product.rating === null ? "Sem nota" : `${number.format(product.rating)}/5 · ${number.format(product.rating_count)} avaliações`;
  footer.append(element("strong", currency.format(product.price)), element("span", rating, "rating"));
  content.append(element("p", categoryLabel(product.category), "product-category"), element("h2", product.title), footer);
  card.append(photo, content);
  return card;
}

function renderProducts() {
  const query = byId("search").value.trim().toLocaleLowerCase("pt-BR");
  const category = byId("category").value;
  const shown = catalog.filter((product) =>
    (!category || category === product.category) && product.title.toLocaleLowerCase("pt-BR").includes(query)
  );
  byId("product-grid").replaceChildren(...shown.map(productCard));
  byId("product-count").textContent = shown.length
    ? `${number.format(shown.length)} de ${number.format(catalog.length)} produtos`
    : catalog.length ? "Nenhum produto encontrado para esses filtros." : "";
}

async function loadProducts() {
  status("products-status", "Carregando catálogo…");
  try {
    catalog = await (await request("/products")).json();
    const select = byId("category");
    const selected = select.value;
    const names = [...new Set(catalog.map((product) => product.category))];
    names.sort((a, b) => categoryLabel(a).localeCompare(categoryLabel(b), "pt-BR"));
    select.replaceChildren(new Option("Todas as categorias", ""), ...names.map((name) => new Option(categoryLabel(name), name)));
    select.value = names.includes(selected) ? selected : "";
    renderProducts();
    status("products-status", catalog.length ? "" : "Sincronize o catálogo para carregar os primeiros produtos.");
    return true;
  } catch (error) {
    status("products-status", error.message, true);
    return false;
  }
}

function metricRow(label, value) {
  const row = element("div", "", "metric-row");
  row.append(element("span", label), element("strong", value));
  return row;
}

async function loadMetrics() {
  status("metrics-status", "Carregando métricas…");
  try {
    const metrics = await (await request("/insights/metrics")).json();
    byId("metric-products").textContent = number.format(metrics.product_count);
    byId("metric-categories").textContent = number.format(metrics.category_count);
    byId("metric-price").textContent = metrics.average_price === null ? "—" : currency.format(metrics.average_price);
    const largest = Math.max(1, ...metrics.categories.map((category) => category.products));
    const chart = metrics.categories.map((category) => {
      const item = element("li");
      const bar = element("meter");
      bar.max = largest;
      bar.value = category.products;
      bar.setAttribute("aria-hidden", "true");
      item.append(metricRow(categoryLabel(category.category), number.format(category.products)), bar);
      return item;
    });
    const ranking = metrics.top_products.map((product) => {
      const item = element("li");
      item.append(metricRow(product.title, `${number.format(product.rating)}/5`));
      return item;
    });
    byId("category-chart").replaceChildren(...(chart.length ? chart : [element("li", "Catálogo vazio.")]));
    byId("top-products").replaceChildren(...(ranking.length ? ranking : [element("li", "Nenhum produto avaliado.")]));
    status("metrics-status", "");
  } catch (error) {
    status("metrics-status", error.message, true);
  }
}

function renderReport(markdown) {
  const report = byId("report");
  report.replaceChildren();
  for (const line of markdown.split(/\r?\n/)) {
    const content = line.trim();
    if (!content || /^[-*_]{3,}$/.test(content)) continue;
    const heading = /^#{1,6}\s+/.test(content);
    const text = content.replace(/^#{1,6}\s+/, "").replaceAll("**", "");
    report.append(element(heading ? "h3" : "p", text.replace(/^[-*]\s+/, "• ")));
  }
}

async function loadReport() {
  const token = ++reportRequest;
  const id = byId("reports").value;
  byId("report").replaceChildren();
  if (!id) {
    status("report-status", "Nenhum relatório gerado.");
    return;
  }

  status("report-status", "Carregando relatório…");
  try {
    const markdown = await (await request(`/insights/history/${encodeURIComponent(id)}`)).text();
    if (token !== reportRequest) return;
    renderReport(markdown);
    status("report-status", "");
  } catch (error) {
    if (token === reportRequest) status("report-status", error.message, true);
  }
}

async function loadHistory() {
  try {
    const reports = await (await request("/insights/history")).json();
    byId("reports").replaceChildren(...reports.map((report) => new Option(date.format(new Date(report.created_at)), report.id)));
    byId("report-picker").hidden = !reports.length;
    await loadReport();
  } catch (error) {
    status("report-status", error.message, true);
  }
}

function showPanel() {
  const insights = window.location.hash === "#insights";
  byId("products-panel").hidden = insights;
  byId("insights-panel").hidden = !insights;
  byId(insights ? "insights-link" : "products-link").setAttribute("aria-current", "page");
  byId(insights ? "products-link" : "insights-link").removeAttribute("aria-current");
  if (insights) {
    loadMetrics();
    loadHistory();
  } else {
    loadProducts();
  }
}

byId("search").addEventListener("input", renderProducts);
byId("category").addEventListener("change", renderProducts);
byId("reports").addEventListener("change", loadReport);
byId("import").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  status("products-status", "Sincronizando produtos da Fake Store…");
  try {
    const result = await (await request("/products/import", { method: "POST" })).json();
    if (await loadProducts()) status("products-status", `${number.format(result.imported)} produtos sincronizados.`);
    if (!byId("insights-panel").hidden) loadMetrics();
  } catch (error) {
    status("products-status", error.message, true);
  } finally {
    button.disabled = false;
  }
});

byId("generate").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  button.textContent = "Gerando relatório…";
  status("report-status", "Aguardando o Ollama…");
  try {
    await request("/insights", { method: "POST" });
    await loadHistory();
  } catch (error) {
    status("report-status", error.message, true);
  } finally {
    button.disabled = false;
    button.textContent = "Gerar relatório";
  }
});

window.addEventListener("hashchange", showPanel);
showPanel();
