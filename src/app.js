"use strict";

// Página da interface local. Só mostra dados e dispara os scripts do servidor.
// Todo texto vindo do servidor entra na página com textContent (nunca innerHTML).

const $ = (id) => document.getElementById(id);
const estado = { livro: "", paginas: 0, capituloAberto: "", sujo: false, tarefaAnterior: "ocioso" };

async function api(caminho, corpo) {
  const opcoes = corpo === undefined
    ? { method: "GET" }
    : { method: "POST", headers: { "Content-Type": "application/json", "X-Interface": "1" }, body: JSON.stringify(corpo) };
  const resposta = await fetch(caminho, opcoes);
  const dados = await resposta.json().catch(() => ({}));
  if (!resposta.ok) throw new Error(dados.erro || `Erro ${resposta.status}`);
  return dados;
}

function mensagem(id, texto, tipo) {
  const el = $(id);
  el.textContent = texto || "";
  el.className = "mensagem" + (tipo ? " " + tipo : "");
}

function limpar(el) {
  while (el.firstChild) el.removeChild(el.firstChild);
}

function formatarBytes(n) {
  return n > 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB";
}

// ------------------------------------------------------------------ livros
async function carregarLivros() {
  const { livros } = await api("/api/livros");
  const sel = $("livro");
  limpar(sel);
  for (const slug of livros) {
    const op = document.createElement("option");
    op.value = slug;
    op.textContent = slug;
    sel.appendChild(op);
  }
  if (!livros.length) {
    $("infoLivro").textContent = "Nenhum livro em livros/. Crie livros/<nome>/<nome>.pdf.";
    return;
  }
  estado.livro = livros.includes(estado.livro) ? estado.livro : livros[0];
  sel.value = estado.livro;
  await carregarLivro();
}

async function carregarLivro() {
  if (!estado.livro) return;
  const info = await api("/api/livro?livro=" + encodeURIComponent(estado.livro));
  estado.paginas = info.paginas;
  $("infoLivro").textContent = info.pdf ? `${info.pdf}, ${info.paginas} páginas` : "Sem PDF nesta pasta";
  $("pgTotal").textContent = info.paginas ? `de ${info.paginas}` : "";
  $("pgNumero").max = info.paginas || 1;
  if (!$("gTitulo").value) $("gTitulo").value = estado.livro.replace(/-/g, " ").replace(/^./, (c) => c.toUpperCase());

  const lt = $("listaTextos");
  limpar(lt);
  $("semTextos").hidden = info.textos.length > 0;
  for (const t of info.textos) {
    const li = document.createElement("li");
    const nome = document.createElement("span");
    nome.textContent = `${t.nome} (${t.palavras} palavras)`;
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "leve";
    botao.textContent = "Revisar";
    botao.addEventListener("click", () => abrirTexto(t.nome));
    li.append(nome, botao);
    lt.appendChild(li);
  }

  const la = $("listaAudios");
  limpar(la);
  $("semAudios").hidden = info.audios.length > 0;
  for (const a of info.audios) {
    const li = document.createElement("li");
    const nome = document.createElement("span");
    nome.textContent = `${a.nome} (${formatarBytes(a.bytes)})` + (a.completo ? " [livro inteiro]" : "");
    const acoes = document.createElement("span");
    const ouvir = document.createElement("button");
    ouvir.type = "button";
    ouvir.className = "leve";
    ouvir.textContent = "Ouvir";
    const url = `/api/audio?livro=${encodeURIComponent(estado.livro)}&arquivo=${encodeURIComponent(a.arquivo)}`;
    ouvir.addEventListener("click", () => {
      const p = $("player");
      p.src = url;
      p.play().catch(() => {});
    });
    const baixar = document.createElement("a");
    baixar.href = url;
    baixar.download = a.arquivo.split("/").pop();
    baixar.textContent = " Baixar";
    acoes.append(ouvir, baixar);
    li.append(nome, acoes);
    la.appendChild(li);
  }
}

// ------------------------------------------------------------------ revisão
function atualizarPagina() {
  const n = parseInt($("pgNumero").value, 10);
  const img = $("pgImagem");
  if (!estado.livro || !Number.isInteger(n) || n < 1 || (estado.paginas && n > estado.paginas)) {
    img.hidden = true;
    return;
  }
  img.hidden = false;
  img.src = `/api/pagina?livro=${encodeURIComponent(estado.livro)}&pagina=${n}`;
}

function mudarPagina(delta) {
  const atual = parseInt($("pgNumero").value, 10) || 1;
  const novo = Math.min(Math.max(1, atual + delta), estado.paginas || 1);
  $("pgNumero").value = novo;
  atualizarPagina();
}

async function abrirTexto(nome) {
  if (estado.sujo && !confirm("Há alterações não salvas no texto aberto. Descartar?")) return;
  try {
    const dados = await api(`/api/texto?livro=${encodeURIComponent(estado.livro)}&nome=${encodeURIComponent(nome)}`);
    estado.capituloAberto = nome;
    estado.sujo = false;
    $("txConteudo").value = dados.conteudo;
    $("txConteudo").disabled = false;
    $("btnSalvar").disabled = true;
    $("txNome").textContent = nome;
    contarPalavras();
    mensagem("msgSalvar", "");
    $("txConteudo").scrollIntoView({ behavior: "smooth", block: "center" });
  } catch (e) {
    mensagem("msgSalvar", e.message, "erro");
  }
}

function contarPalavras() {
  const n = $("txConteudo").value.trim().split(/\s+/).filter(Boolean).length;
  $("txPalavras").textContent = `${n} palavras`;
}

async function salvarTexto() {
  try {
    const r = await api("/api/texto", { livro: estado.livro, nome: estado.capituloAberto, conteudo: $("txConteudo").value });
    estado.sujo = false;
    $("btnSalvar").disabled = true;
    mensagem("msgSalvar", `Salvo (${r.palavras} palavras). Se o áudio deste capítulo já existe, apague o MP3 dele para gerar de novo.`, "ok");
    await carregarLivro();
  } catch (e) {
    mensagem("msgSalvar", e.message, "erro");
  }
}

// ------------------------------------------------------------------ OCR e geração
async function sugerirCapitulo() {
  const n = parseInt($("ocrNumero").value, 10);
  if (!Number.isInteger(n) || n < 1 || n > 99) return;
  $("ocrNome").value = "capitulo" + String(n).padStart(2, "0");
  $("ocrInicio").value = n;
  $("ocrFim").value = n + 1;
  try {
    const r = await api("/api/titulo-sugerido", { numero: n });
    $("ocrTitulo").value = r.titulo;
  } catch (e) {
    /* o título é opcional */
  }
}

async function enviarOcr(ev) {
  ev.preventDefault();
  mensagem("msgOcr", "");
  try {
    await api("/api/ocr", {
      livro: estado.livro,
      nome: $("ocrNome").value,
      primeira: $("ocrPrimeira").value,
      ultima: $("ocrUltima").value,
      inicio: $("ocrInicio").value,
      fim: $("ocrFim").value,
      titulo: $("ocrTitulo").value,
      sobrescrever: $("ocrSobrescrever").checked,
    });
    mensagem("msgOcr", "OCR iniciado. Acompanhe no quadro de tarefa no topo.", "ok");
    verTarefa();
  } catch (e) {
    mensagem("msgOcr", e.message, "erro");
  }
}

async function enviarGeracao(ev) {
  ev.preventDefault();
  mensagem("msgGerar", "");
  try {
    await api("/api/gerar", {
      livro: estado.livro,
      voz: $("gVoz").value,
      velocidade: $("gVelocidade").value,
      autor: $("gAutor").value,
      titulo: $("gTitulo").value,
    });
    mensagem("msgGerar", "Geração iniciada. Pode fechar a página: o servidor continua trabalhando.", "ok");
    verTarefa();
  } catch (e) {
    mensagem("msgGerar", e.message, "erro");
  }
}

// ------------------------------------------------------------------ tarefa em andamento
const ROTULO = { ocioso: "ocioso", rodando: "rodando", concluido: "concluído", erro: "com erro", cancelado: "cancelado" };

async function verTarefa() {
  let t;
  try {
    t = await api("/api/tarefa");
  } catch (e) {
    return;
  }
  const painel = $("painelTarefa");
  painel.hidden = t.estado === "ocioso";
  if (t.estado !== "ocioso") {
    $("tarefaTitulo").textContent = t.titulo;
    const selo = $("tarefaEstado");
    selo.textContent = ROTULO[t.estado] || t.estado;
    selo.className = "selo " + t.estado;
    $("tarefaPasso").textContent = t.estado === "rodando" ? "Passo: " + t.passo : "";
    $("tarefaLog").textContent = t.log.join("\n");
    $("tarefaLog").scrollTop = $("tarefaLog").scrollHeight;
    $("btnCancelar").hidden = t.estado !== "rodando";
  }
  if (estado.tarefaAnterior === "rodando" && t.estado !== "rodando") await carregarLivro();
  estado.tarefaAnterior = t.estado;
}

// ------------------------------------------------------------------ início
function ligar() {
  $("livro").addEventListener("change", async (e) => {
    estado.livro = e.target.value;
    await carregarLivro();
    atualizarPagina();
  });
  $("pgAnterior").addEventListener("click", () => mudarPagina(-1));
  $("pgProxima").addEventListener("click", () => mudarPagina(1));
  $("pgNumero").addEventListener("change", atualizarPagina);
  $("txConteudo").addEventListener("input", () => {
    estado.sujo = true;
    $("btnSalvar").disabled = false;
    contarPalavras();
  });
  $("btnSalvar").addEventListener("click", salvarTexto);
  $("ocrNumero").addEventListener("change", sugerirCapitulo);
  $("formOcr").addEventListener("submit", enviarOcr);
  $("formGerar").addEventListener("submit", enviarGeracao);
  $("btnCancelar").addEventListener("click", async () => {
    try {
      await api("/api/cancelar", {});
    } catch (e) {
      /* a tarefa pode já ter terminado */
    }
    verTarefa();
  });
  window.addEventListener("beforeunload", (e) => {
    if (estado.sujo) e.preventDefault();
  });
}

ligar();
sugerirCapitulo();
carregarLivros().then(atualizarPagina).catch((e) => {
  $("infoLivro").textContent = e.message;
});
verTarefa();
setInterval(verTarefa, 2000);
