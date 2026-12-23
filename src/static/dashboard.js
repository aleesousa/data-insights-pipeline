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
const svgNamespace = "http://www.w3.org/2000/svg";
let catalog = [];
let catalogRequest = null;
let activeCategory = null;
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

function plural(count, singular, pluralForm) {
  return `${number.format(count)} ${count === 1 ? singular : pluralForm}`;
}

function starIcon() {
  const svg = document.createElementNS(svgNamespace, "svg");
  const use = document.createElementNS(svgNamespace, "use");
  svg.setAttribute("class", "icon star");
  svg.setAttribute("aria-hidden", "true");
  use.setAttribute("href", "#icon-star");
  svg.append(use);
  return svg;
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
  const rating = element("span", "", "rating");
  if (product.rating === null) {
    rating.textContent = "Sem nota";
  } else {
    rating.append(starIcon(), `${number.format(product.rating)}/5 · ${plural(product.rating_count, "avaliação", "avaliações")}`);
  }
  footer.append(element("strong", currency.format(product.price)), rating);
  content.append(element("p", categoryLabel(product.category), "product-category"), element("h2", product.title), footer);
  card.append(photo, content);
  return card;
}

function parseRoute() {
  const hash = window.location.hash;
  if (hash === "#insights") return { panel: "insights", category: null };
  if (!hash.startsWith("#produtos/")) return { panel: "products", category: null };
  const raw = hash.slice("#produtos/".length);
  try {
    return { panel: "products", category: decodeURIComponent(raw) || null };
  } catch {
    return { panel: "products", category: raw };
  }
}

const categoryHash = (name) => name ? `#produtos/${encodeURIComponent(name)}` : "#produtos";

function buildCategories(products) {
  const counts = new Map();
  for (const product of products) counts.set(product.category, (counts.get(product.category) ?? 0) + 1);
  return [...counts]
    .map(([name, count]) => ({ name, label: categoryLabel(name), count }))
    .sort((a, b) => a.label.localeCompare(b.label, "pt-BR"));
}

function renderCategoryNav(categoryList, route) {
  const items = [{ name: null, label: "Todas as categorias" }, ...categoryList].map((category) => {
    const item = element("li");
    const link = element("a", category.label);
    link.href = categoryHash(category.name);
    if (route.panel === "products" && route.category === category.name) link.setAttribute("aria-current", "page");
    item.append(link);
    return item;
  });
  byId("category-nav").replaceChildren(...items);
}

function renderCategorySelect(categoryList) {
  const select = byId("category");
  select.replaceChildren(new Option("Todas as categorias", ""), ...categoryList.map((category) => new Option(category.label, category.name)));
  select.value = activeCategory ?? "";
}

function renderProducts() {
  const query = byId("search").value.trim().toLocaleLowerCase("pt-BR");
  const inCategory = catalog.filter((product) => !activeCategory || product.category === activeCategory);
  const shown = inCategory.filter((product) => product.title.toLocaleLowerCase("pt-BR").includes(query));
  byId("product-grid").replaceChildren(...shown.map(productCard));
  let count = "";
  if (shown.length) count = `${number.format(shown.length)} de ${plural(inCategory.length, "produto", "produtos")}`;
  else if (inCategory.length) count = activeCategory ? "Nenhum produto desta categoria corresponde à busca." : "Nenhum produto corresponde à busca.";
  byId("product-count").textContent = count;
}

async function loadProducts() {
  status("products-status", "Carregando catálogo…");
  try {
    catalog = await (await request("/products")).json();
    status("products-status", "");
    return true;
  } catch (error) {
    status("products-status", error.message, true);
    return false;
  }
}

function ensureCatalog(reload = false) {
  if (reload || !catalogRequest) {
    catalogRequest = loadProducts().then((loaded) => {
      if (!loaded) catalogRequest = null;
      return loaded;
    });
  }
  return catalogRequest;
}

function showCategory(requested) {
  const categoryList = buildCategories(catalog);
  const category = categoryList.find((item) => item.name === requested) ?? null;
  const notFound = requested !== null && category === null;
  if (notFound) history.replaceState(null, "", "#produtos");
  activeCategory = category?.name ?? null;
  renderCategoryNav(categoryList, { panel: "products", category: activeCategory });
  renderCategorySelect(categoryList);
  byId("products-title").textContent = category ? category.label : "Todas as categorias";
  byId("products-description").textContent = category
    ? `${plural(category.count, "produto", "produtos")} nesta categoria, dos mais bem avaliados para os demais.`
    : `${plural(catalog.length, "produto", "produtos")} em ${plural(categoryList.length, "categoria", "categorias")}, dos mais bem avaliados para os demais.`;
  renderProducts();
  if (notFound) status("products-status", "Categoria não encontrada. Exibindo todas as categorias.");
  else status("products-status", catalog.length ? "" : "Sincronize o catálogo para carregar os primeiros produtos.");
  return !notFound;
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

const reportSections = [
  { key: "resumo", match: "resumo", title: "Resumo executivo" },
  { key: "recomendacoes", match: "recomenda", title: "Recomendações", note: "Da mais para a menos importante" },
  { key: "alertas", match: "alerta", title: "Alertas e riscos" },
  { key: "achados", match: "achado", title: "Principais achados", note: "Calculados a partir do catálogo, sem passar pelo modelo" },
];

const cleanText = (text) => text
  .replace(/[\p{Extended_Pictographic}\u{FE0F}\u{200D}]/gu, "")
  .replaceAll("**", "")
  .replace(/\s+/g, " ")
  .trim();

const plainKey = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

function parseReport(markdown) {
  const parsed = { title: "", sections: [] };
  let section = null;
  for (const line of markdown.split(/\r?\n/)) {
    const content = line.trim();
    if (!content || /^[-*_]{3,}$/.test(content)) continue;
    if (/^#\s/.test(content)) {
      parsed.title = cleanText(content.slice(2));
    } else if (/^#{2,6}\s/.test(content)) {
      const heading = cleanText(content.replace(/^#+\s/, ""));
      const known = reportSections.find((item) => plainKey(heading).includes(item.match));
      section = { heading, known, paragraphs: [], items: [], ordered: false };
      parsed.sections.push(section);
    } else {
      if (!section) {
        section = { heading: "", known: null, paragraphs: [], items: [], ordered: false };
        parsed.sections.push(section);
      }
      const bullet = content.match(/^(?:[-*•]|(\d+)[.)])\s+(.*)$/);
      if (bullet) {
        section.items.push(cleanText(bullet[2]));
        if (bullet[1]) section.ordered = true;
      } else {
        section.paragraphs.push(cleanText(content));
      }
    }
  }
  return parsed;
}

function reportTitle(title) {
  const when = title.match(/(\d{2}\/\d{2}\/\d{4})\s+(\d{2}:\d{2})/);
  return when ? `Relatório de ${when[1]} às ${when[2]}` : title || "Relatório";
}

function reportBlock(section) {
  const block = element("section", "", `report-section ${section.known ? `report-${section.known.key}` : "report-generic"}`);
  if (section.heading || section.known) {
    const header = element("header", "", "report-section-heading");
    header.append(element("h4", section.known?.title ?? section.heading));
    if (section.known?.note) header.append(element("p", section.known.note));
    block.append(header);
  }
  for (const paragraph of section.paragraphs) block.append(element("p", paragraph));
  if (section.items.length) {
    const list = element(section.ordered ? "ol" : "ul");
    for (const item of section.items) list.append(element("li", item));
    block.append(list);
  }
  return block;
}

function renderReport(markdown) {
  const parsed = parseReport(markdown);
  const order = (section) => {
    const index = reportSections.findIndex((item) => item === section.known);
    return index === -1 ? reportSections.length : index;
  };
  const sections = [...parsed.sections].sort((a, b) => order(a) - order(b));
  const lead = sections.find((section) => section.known?.key === "resumo");
  const actions = sections.filter((section) => ["recomendacoes", "alertas"].includes(section.known?.key));
  const rest = sections.filter((section) => section !== lead && !actions.includes(section));

  const report = byId("report");
  const children = [element("h3", reportTitle(parsed.title), "report-title-text")];
  if (lead) children.push(reportBlock(lead));
  if (actions.length) {
    const columns = element("div", "", "report-columns");
    columns.append(...actions.map(reportBlock));
    children.push(columns);
  }
  children.push(...rest.map(reportBlock));
  report.replaceChildren(...children);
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

async function showPanel() {
  const route = parseRoute();
  const insights = route.panel === "insights";
  byId("products-panel").hidden = insights;
  byId("insights-panel").hidden = !insights;
  byId(insights ? "insights-link" : "products-link").setAttribute("aria-current", "page");
  byId(insights ? "products-link" : "insights-link").removeAttribute("aria-current");
  if (insights) {
    loadMetrics();
    loadHistory();
    if (await ensureCatalog()) renderCategoryNav(buildCategories(catalog), route);
  } else if (await ensureCatalog()) {
    const current = parseRoute();
    if (current.panel === "products") showCategory(current.category);
  }
}

byId("search").addEventListener("input", renderProducts);
byId("category").addEventListener("change", (event) => {
  window.location.hash = categoryHash(event.currentTarget.value);
});
byId("reports").addEventListener("change", loadReport);
byId("import").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  status("products-status", "Sincronizando produtos da Fake Store…");
  try {
    const result = await (await request("/products/import", { method: "POST" })).json();
    if (await ensureCatalog(true)) {
      const route = parseRoute();
      if (route.panel !== "products") {
        renderCategoryNav(buildCategories(catalog), route);
      } else if (showCategory(route.category)) {
        status("products-status", `${plural(result.imported, "produto sincronizado", "produtos sincronizados")}.`);
      }
    }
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
  status("report-status", "Aguardando o modelo de IA…");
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
