/* MoodyAI frontend — zero external libraries, strict XSS escaping, 100% local assets */

const state = {
  settings: null,
  conversations: [],
  activeConversationId: null,
  messages: [],
  notes: [],
  activeNoteFilename: null,
  images: [],
  videos: [],
  prompts: [],
  pendingAttachments: [],
  studioRefFile: null,
  activeView: "chat",
  studioMode: "image",
  studioRatio: "1:1",
  sending: false,
  videoPollTimer: null,
  recognition: null,
  recording: false,
  conversationMode: false,
  speaking: false,
  voices: [],
  currentAudio: null,
  user: null,
  authMode: "login",
  actionMode: null,
};

const $ = (id) => document.getElementById(id);

const els = {
  authScreen: $("authScreen"),
  appShell: $("appShell"),
  guestContinueBtn: $("guestContinueBtn"),
  authForm: $("authForm"),
  authNameField: $("authNameField"),
  authNameInput: $("authNameInput"),
  authEmailInput: $("authEmailInput"),
  authPasswordInput: $("authPasswordInput"),
  authError: $("authError"),
  authSubmitBtn: $("authSubmitBtn"),
  authHint: $("authHint"),
  accountStrip: $("accountStrip"),
  accountName: $("accountName"),
  accountEmail: $("accountEmail"),
  logoutBtn: $("logoutBtn"),
  sidebar: $("sidebar"),
  openSidebarBtn: $("openSidebarBtn"),
  closeSidebarBtn: $("closeSidebarBtn"),
  brandName: $("brandName"),
  topbarTitle: $("topbarTitle"),
  moodSelect: $("moodSelect"),
  privacyPill: $("privacyPill"),
  privacyLabel: $("privacyLabel"),
  newChatBtn: $("newChatBtn"),
  conversationList: $("conversationList"),
  notesCountBadge: $("notesCountBadge"),
  imagesCountBadge: $("imagesCountBadge"),
  promptsCountBadge: $("promptsCountBadge"),
  chatSearchInput: $("chatSearchInput"),
  convModeBtn: $("convModeBtn"),
  convModeBtnLabel: $("convModeBtnLabel"),
  summarizeChatBtn: $("summarizeChatBtn"),
  exportChatBtn: $("exportChatBtn"),
  convModeBar: $("convModeBar"),
  convOrbBtn: $("convOrbBtn"),
  convStatusTitle: $("convStatusTitle"),
  convStatusSub: $("convStatusSub"),
  convAutoListen: $("convAutoListen"),
  convLangSelect: $("convLangSelect"),
  convVoiceSelect: $("convVoiceSelect"),
  convTestVoiceBtn: $("convTestVoiceBtn"),
  convStopSpeakBtn: $("convStopSpeakBtn"),
  convSummarizeBtn: $("convSummarizeBtn"),
  convExitBtn: $("convExitBtn"),
  themeToggleBtn: $("themeToggleBtn"),
  paletteQuickBtn: $("paletteQuickBtn"),
  paletteSwatches: $("paletteSwatches"),
  customAccentInput: $("customAccentInput"),
  customAccentHex: $("customAccentHex"),
  surfaceToneSelect: $("surfaceToneSelect"),
  pastelBgSwatches: $("pastelBgSwatches"),
  customBgInput: $("customBgInput"),
  customBgHex: $("customBgHex"),
  resetBgBtn: $("resetBgBtn"),
  themeIconSun: $("themeIconSun"),
  themeIconMoon: $("themeIconMoon"),
  openSettingsBtn: $("openSettingsBtn"),
  bannerSettingsBtn: $("bannerSettingsBtn"),
  setupBanner: $("setupBanner"),
  welcomeScreen: $("welcomeScreen"),
  chatScroll: $("chatScroll"),
  messagesList: $("messagesList"),
  chatForm: $("chatForm"),
  chatInput: $("chatInput"),
  sendBtn: $("sendBtn"),
  composerDropZone: $("composerDropZone"),
  attachmentTray: $("attachmentTray"),
  fileAttachInput: $("fileAttachInput"),
  attachBtn: $("attachBtn"),
  voiceBtn: $("voiceBtn"),
  chipSearchBtn: $("chipSearchBtn"),
  chipNoteBtn: $("chipNoteBtn"),
  chipImageBtn: $("chipImageBtn"),
  chipVideoBtn: $("chipVideoBtn"),
  notesSearchInput: $("notesSearchInput"),
  newNoteBtn: $("newNoteBtn"),
  notesList: $("notesList"),
  notesEmpty: $("notesEmpty"),
  notesForm: $("notesForm"),
  noteTitleInput: $("noteTitleInput"),
  noteContentInput: $("noteContentInput"),
  noteMeta: $("noteMeta"),
  saveNoteBtn: $("saveNoteBtn"),
  deleteNoteBtn: $("deleteNoteBtn"),
  askAboutNoteBtn: $("askAboutNoteBtn"),
  studioForm: $("studioForm"),
  studioPrompt: $("studioPrompt"),
  studioGenBtn: $("studioGenBtn"),
  studioSubText: $("studioSubText"),
  videoOpts: $("videoOpts"),
  videoDuration: $("videoDuration"),
  videoResolution: $("videoResolution"),
  galleryGrid: $("galleryGrid"),
  videoGrid: $("videoGrid"),
  studioRefRow: $("studioRefRow"),
  studioRefInput: $("studioRefInput"),
  studioRefBtn: $("studioRefBtn"),
  studioRefLabel: $("studioRefLabel"),
  studioRefClearBtn: $("studioRefClearBtn"),
  promptForm: $("promptForm"),
  promptTitleInput: $("promptTitleInput"),
  promptCategoryInput: $("promptCategoryInput"),
  promptBodyInput: $("promptBodyInput"),
  promptGrid: $("promptGrid"),
  settingsDialog: $("settingsDialog"),
  settingsForm: $("settingsForm"),
  closeSettingsBtn: $("closeSettingsBtn"),
  cancelSettingsBtn: $("cancelSettingsBtn"),
  setStrictOffline: $("setStrictOffline"),
  setWebSearch: $("setWebSearch"),
  setProvider: $("setProvider"),
  setAssistantName: $("setAssistantName"),
  setCustomInstructions: $("setCustomInstructions"),
  setTemperature: $("setTemperature"),
  tempValueLabel: $("tempValueLabel"),
  setVoiceId: $("setVoiceId"),
  setSpeechLang: $("setSpeechLang"),
  setTestVoiceBtn: $("setTestVoiceBtn"),
  setVoiceRate: $("setVoiceRate"),
  voiceRateLabel: $("voiceRateLabel"),
  setVoicePitch: $("setVoicePitch"),
  voicePitchLabel: $("voicePitchLabel"),
  setOllamaUrl: $("setOllamaUrl"),
  setOllamaModel: $("setOllamaModel"),
  ollamaModelsList: $("ollamaModelsList"),
  detectOllamaBtn: $("detectOllamaBtn"),
  ollamaStatusText: $("ollamaStatusText"),
  setOpenaiKey: $("setOpenaiKey"),
  setOpenaiModel: $("setOpenaiModel"),
  openaiKeyBadge: $("openaiKeyBadge"),
  setOpenrouterKey: $("setOpenrouterKey"),
  setOpenrouterModel: $("setOpenrouterModel"),
  openrouterKeyBadge: $("openrouterKeyBadge"),
  setGroqKey: $("setGroqKey"),
  setGroqModel: $("setGroqModel"),
  groqKeyBadge: $("groqKeyBadge"),
  setAnthropicKey: $("setAnthropicKey"),
  setAnthropicModel: $("setAnthropicModel"),
  anthropicKeyBadge: $("anthropicKeyBadge"),
  setGeminiKey: $("setGeminiKey"),
  setGeminiChatModel: $("setGeminiChatModel"),
  setGeminiImageModel: $("setGeminiImageModel"),
  geminiKeyBadge: $("geminiKeyBadge"),
  setHiggsfieldKey: $("setHiggsfieldKey"),
  setHiggsfieldVideoModel: $("setHiggsfieldVideoModel"),
  higgsfieldKeyBadge: $("higgsfieldKeyBadge"),
  setFalKey: $("setFalKey"),
  setFalVideoModel: $("setFalVideoModel"),
  falKeyBadge: $("falKeyBadge"),
  settingsStorageInfo: $("settingsStorageInfo"),
  lightboxDialog: $("lightboxDialog"),
  lightboxImg: $("lightboxImg"),
  lightboxPrompt: $("lightboxPrompt"),
  lightboxDownload: $("lightboxDownload"),
  closeLightboxBtn: $("closeLightboxBtn"),
  toastStack: $("toastStack"),
};

function esc(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function toast(msg, kind = "") {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.textContent = msg;
  els.toastStack.appendChild(el);
  setTimeout(() => el.remove(), 3400);
}

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }
  if (!res.ok) {
    if (res.status === 401 && !url.startsWith("/api/auth/")) {
      showAuthScreen(true);
    }
    throw new Error(data?.detail || data?.error || `Request failed (${res.status})`);
  }
  return data;
}

/* Safe lightweight Markdown renderer (no external deps, XSS-escaped) */
function renderMarkdown(raw) {
  const text = String(raw ?? "");
  const segments = [];
  const codeBlockRe = /```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g;
  let lastIdx = 0;
  let match;
  while ((match = codeBlockRe.exec(text)) !== null) {
    if (match.index > lastIdx) {
      segments.push({ type: "text", val: text.slice(lastIdx, match.index) });
    }
    segments.push({ type: "code", lang: match[1] || "text", val: match[2].replace(/\n$/, "") });
    lastIdx = match.index + match[0].length;
  }
  if (lastIdx < text.length) {
    segments.push({ type: "text", val: text.slice(lastIdx) });
  }

  return segments
    .map((seg) => {
      if (seg.type === "code") {
        const encoded = esc(seg.val);
        return `<div class="code-block"><div class="code-header"><span>${esc(seg.lang)}</span><button type="button" class="copy-code-btn" data-copy>Copy</button></div><pre><code>${encoded}</code></pre></div>`;
      }
      return renderInlineBlocks(seg.val);
    })
    .join("");
}

function renderInline(line) {
  let s = esc(line);
  s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
  s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  s = s.replace(/\*([^*]+)\*/g, "<em>$1</em>");
  s = s.replace(
    /\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
  );
  return s;
}

function renderInlineBlocks(text) {
  const lines = text.split("\n");
  const out = [];
  let inList = false;

  const closeList = () => {
    if (inList) {
      out.push("</ul>");
      inList = false;
    }
  };

  for (const rawLine of lines) {
    const line = rawLine.trimEnd();
    if (!line.trim()) {
      closeList();
      continue;
    }
    if (line.startsWith("### ")) {
      closeList();
      out.push(`<h3>${renderInline(line.slice(4))}</h3>`);
    } else if (line.startsWith("## ")) {
      closeList();
      out.push(`<h2>${renderInline(line.slice(3))}</h2>`);
    } else if (line.startsWith("# ")) {
      closeList();
      out.push(`<h1>${renderInline(line.slice(2))}</h1>`);
    } else if (/^[-*]\s+/.test(line.trim())) {
      if (!inList) {
        out.push("<ul>");
        inList = true;
      }
      out.push(`<li>${renderInline(line.trim().slice(2))}</li>`);
    } else {
      closeList();
      out.push(`<p>${renderInline(line)}</p>`);
    }
  }
  closeList();
  return out.join("");
}

/* Theme & Color Customization */
const PALETTES = {
  ember: "#df8252",
  ocean: "#4da6ff",
  forest: "#48b586",
  lavender: "#a78bfa",
  rose: "#e8798f",
  gold: "#e0b354",
};

function hexToRgb(hex) {
  const clean = String(hex || "").replace("#", "");
  if (!/^[0-9a-fA-F]{6}$/.test(clean)) return { r: 223, g: 130, b: 82 };
  return {
    r: parseInt(clean.slice(0, 2), 16),
    g: parseInt(clean.slice(2, 4), 16),
    b: parseInt(clean.slice(4, 6), 16),
  };
}

function adjustHex(hex, delta) {
  const { r, g, b } = hexToRgb(hex);
  const clamp = (n) => Math.max(0, Math.min(255, Math.round(n)));
  const toHex = (n) => clamp(n).toString(16).padStart(2, "0");
  return `#${toHex(r + delta)}${toHex(g + delta)}${toHex(b + delta)}`;
}

function applyAccentColor(hex, paletteName = "") {
  const { r, g, b } = hexToRgb(hex);
  const isLight = (document.documentElement.getAttribute("data-theme") || "dark") === "light";
  const root = document.documentElement;
  root.style.setProperty("--accent", hex);
  root.style.setProperty("--accent-hover", adjustHex(hex, isLight ? -20 : 18));
  root.style.setProperty("--accent-soft", `rgba(${r}, ${g}, ${b}, ${isLight ? 0.13 : 0.16})`);
  localStorage.setItem("moodyai_accent", hex);
  localStorage.setItem("moodyai_palette", paletteName);
  if (els.customAccentInput) els.customAccentInput.value = hex;
  if (els.customAccentHex) els.customAccentHex.textContent = hex;
  document.querySelectorAll(".swatch-btn").forEach((b) => {
    b.classList.toggle("active", paletteName ? b.dataset.palette === paletteName : false);
  });
}

function applySurfaceTone(tone) {
  const valid = ["warm", "neutral", "midnight", "sage"].includes(tone) ? tone : "warm";
  document.documentElement.setAttribute("data-surface", valid);
  localStorage.setItem("moodyai_surface", valid);
  if (els.surfaceToneSelect) els.surfaceToneSelect.value = valid;
}

function mixHex(hexA, hexB, weightB) {
  const a = hexToRgb(hexA);
  const b = hexToRgb(hexB);
  const w = Math.max(0, Math.min(1, weightB));
  const toHex = (n) => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, "0");
  return `#${toHex(a.r * (1 - w) + b.r * w)}${toHex(a.g * (1 - w) + b.g * w)}${toHex(a.b * (1 - w) + b.b * w)}`;
}

function luminance(hex) {
  const { r, g, b } = hexToRgb(hex);
  const lin = (c) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

const BG_VARS = [
  "--bg", "--bg-elev", "--bg-panel", "--bg-hover", "--bg-user",
  "--border", "--border-strong", "--text", "--text-muted", "--text-faint",
];

function clearCustomBg(save = true) {
  const root = document.documentElement;
  BG_VARS.forEach((v) => root.style.removeProperty(v));
  if (save) localStorage.removeItem("moodyai_custom_bg");
  if (els.customBgHex) els.customBgHex.textContent = "Default";
  document.querySelectorAll(".bg-swatch").forEach((b) => b.classList.remove("active"));
}

function applyCustomBg(hex) {
  if (!/^#[0-9a-fA-F]{6}$/.test(String(hex || ""))) {
    clearCustomBg();
    return;
  }
  const root = document.documentElement;
  const isLightBg = luminance(hex) > 0.45;
  root.setAttribute("data-theme", isLightBg ? "light" : "dark");
  localStorage.setItem("moodyai_theme", isLightBg ? "light" : "dark");
  if (els.themeIconSun && els.themeIconMoon) {
    els.themeIconSun.classList.toggle("hidden", isLightBg);
    els.themeIconMoon.classList.toggle("hidden", !isLightBg);
  }

  root.style.setProperty("--bg", hex);
  if (isLightBg) {
    root.style.setProperty("--bg-elev", mixHex(hex, "#000000", 0.045));
    root.style.setProperty("--bg-panel", mixHex(hex, "#ffffff", 0.62));
    root.style.setProperty("--bg-hover", mixHex(hex, "#000000", 0.085));
    root.style.setProperty("--bg-user", mixHex(hex, "#000000", 0.095));
    root.style.setProperty("--border", mixHex(hex, "#000000", 0.14));
    root.style.setProperty("--border-strong", mixHex(hex, "#000000", 0.24));
    root.style.setProperty("--text", "#1e1b22");
    root.style.setProperty("--text-muted", "#4d4654");
    root.style.setProperty("--text-faint", "#70687a");
  } else {
    root.style.setProperty("--bg-elev", mixHex(hex, "#ffffff", 0.045));
    root.style.setProperty("--bg-panel", mixHex(hex, "#ffffff", 0.085));
    root.style.setProperty("--bg-hover", mixHex(hex, "#ffffff", 0.12));
    root.style.setProperty("--bg-user", mixHex(hex, "#ffffff", 0.14));
    root.style.setProperty("--border", mixHex(hex, "#ffffff", 0.15));
    root.style.setProperty("--border-strong", mixHex(hex, "#ffffff", 0.24));
    root.style.setProperty("--text", "#f3eff7");
    root.style.setProperty("--text-muted", "#b2aac0");
    root.style.setProperty("--text-faint", "#857d94");
  }
  localStorage.setItem("moodyai_custom_bg", hex);
  if (els.customBgInput) els.customBgInput.value = hex;
  if (els.customBgHex) els.customBgHex.textContent = hex;
  document.querySelectorAll(".bg-swatch").forEach((b) => {
    b.classList.toggle("active", (b.dataset.bg || "").toLowerCase() === hex.toLowerCase());
  });
}

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("moodyai_theme", theme);
  const isLight = theme === "light";
  els.themeIconSun.classList.toggle("hidden", isLight);
  els.themeIconMoon.classList.toggle("hidden", !isLight);
  const savedAccent = localStorage.getItem("moodyai_accent") || PALETTES.ember;
  const savedPalette = localStorage.getItem("moodyai_palette") || "ember";
  applyAccentColor(savedAccent, savedPalette);
}

/* Views */
function switchView(viewName) {
  state.activeView = viewName;
  document.querySelectorAll(".nav-tab").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === viewName);
  });
  $("chatView").classList.toggle("active", viewName === "chat");
  $("notesView").classList.toggle("active", viewName === "notes");
  $("studioView").classList.toggle("active", viewName === "studio");
  $("promptsView").classList.toggle("active", viewName === "prompts");
  els.sidebar.classList.remove("open");
  els.exportChatBtn.classList.toggle("hidden", !(viewName === "chat" && state.activeConversationId));
  els.summarizeChatBtn.classList.toggle("hidden", !(viewName === "chat" && state.activeConversationId));

  if (viewName === "chat") {
    const active = state.conversations.find((c) => c.id === state.activeConversationId);
    els.topbarTitle.textContent = active ? active.title : state.settings?.assistant_name || "MoodyAI";
  } else if (viewName === "notes") {
    els.topbarTitle.textContent = "Local Notes";
    loadNotes();
  } else if (viewName === "studio") {
    els.topbarTitle.textContent = "Media Studio";
    loadImages();
    loadVideos();
  } else if (viewName === "prompts") {
    els.topbarTitle.textContent = "Prompt Library";
    loadPrompts();
  }
}

/* Settings & Header Status */
function renderSettingsUI() {
  const s = state.settings;
  if (!s) return;

  els.brandName.textContent = s.assistant_name || "MoodyAI";
  document.title = `${s.assistant_name || "MoodyAI"} — Private Local-First Assistant`;
  if (state.activeView === "chat" && !state.activeConversationId) {
    els.topbarTitle.textContent = s.assistant_name || "MoodyAI";
  }

  // Mood dropdown
  els.moodSelect.innerHTML = (s.mood_presets || [])
    .map((m) => `<option value="${esc(m.id)}" ${m.id === s.mood ? "selected" : ""}>${esc(m.label)}</option>`)
    .join("");
  if (!state.sending) setLiveFace(moodPresetExpression(s.mood));

  // Privacy pill
  const activeProvider = s.active_provider;
  const isLocal = s.strict_offline || activeProvider === "ollama";
  const webOn = !s.strict_offline && s.web_search_enabled !== false;
  els.privacyPill.classList.toggle("cloud", !isLocal || webOn);
  if (s.strict_offline) {
    els.privacyLabel.textContent = "Strict Offline";
  } else if (activeProvider === "ollama" && webOn) {
    els.privacyLabel.textContent = "Ollama + Online Search";
  } else if (activeProvider === "ollama") {
    els.privacyLabel.textContent = "Local Only";
  } else if (activeProvider === "openai") {
    els.privacyLabel.textContent = "Online · OpenAI API";
  } else if (activeProvider === "openrouter") {
    els.privacyLabel.textContent = "Online · OpenRouter";
  } else if (activeProvider === "groq") {
    els.privacyLabel.textContent = "Online · Groq";
  } else if (activeProvider === "anthropic") {
    els.privacyLabel.textContent = "Online · Anthropic API";
  } else if (activeProvider === "gemini") {
    els.privacyLabel.textContent = "Online · Gemini API";
  } else {
    els.privacyLabel.textContent = "Local Only";
  }

  // Setup banner when no cloud keys configured & auto/ollama
  const hasAnyKey =
    s.has_openai_key ||
    s.has_anthropic_key ||
    s.has_gemini_key ||
    s.has_openrouter_key ||
    s.has_groq_key;
  els.setupBanner.classList.toggle("hidden", hasAnyKey || s.provider === "ollama" || s.strict_offline);
}

async function loadSettings() {
  state.settings = await api("/api/settings");
  renderSettingsUI();
}

function openSettingsModal() {
  const s = state.settings;
  if (!s) return;
  els.setStrictOffline.checked = !!s.strict_offline;
  els.setWebSearch.checked = s.web_search_enabled !== false;
  els.setProvider.value = s.provider || "auto";
  els.setAssistantName.value = s.assistant_name || "MoodyAI";
  els.setCustomInstructions.value = s.custom_instructions || "";
  els.setTemperature.value = s.temperature ?? 0.7;
  els.tempValueLabel.textContent = String(s.temperature ?? 0.7);
  els.setVoiceId.value = s.voice_id || "en-US-JennyNeural";
  els.setSpeechLang.value = s.speech_lang || "auto";
  els.convLangSelect.value = s.speech_lang || "auto";
  els.setVoiceRate.value = s.voice_rate ?? 1.0;
  els.voiceRateLabel.textContent = `${Number(s.voice_rate ?? 1.0).toFixed(2).replace(/\.00$/, ".0")}×`;
  els.setVoicePitch.value = s.voice_pitch ?? 0;
  els.voicePitchLabel.textContent = `${s.voice_pitch ?? 0} Hz`;
  els.setOllamaUrl.value = s.ollama_base_url || "http://127.0.0.1:11434";
  els.setOllamaModel.value = s.ollama_model || "qwen2.5:1.5b";
  els.setOpenaiModel.value = s.openai_model || "gpt-6.2-sol";
  els.setOpenrouterModel.value = s.openrouter_model || "openrouter/free";
  els.setGroqModel.value = s.groq_model || "llama-3.3-70b-versatile";
  els.setAnthropicModel.value = s.anthropic_model || "claude-sonnet-5-6";
  els.setGeminiChatModel.value = s.gemini_chat_model || "gemini-3-flash-preview";
  els.setGeminiImageModel.value = s.gemini_image_model || "gemini-3.1-flash-image";
  els.setHiggsfieldVideoModel.value = s.higgsfield_video_model || "bytedance/seedance-2.0/text-to-video";
  els.setFalVideoModel.value = s.fal_video_model || "fal-ai/wan/v2.2-a14b/text-to-video";
  els.setOpenaiKey.value = "";
  els.setOpenrouterKey.value = "";
  els.setGroqKey.value = "";
  els.setAnthropicKey.value = "";
  els.setGeminiKey.value = "";
  els.setHiggsfieldKey.value = "";
  els.setFalKey.value = "";
  els.openaiKeyBadge.textContent = s.has_openai_key ? `Saved (${s.openai_key_preview})` : "Not set";
  els.openrouterKeyBadge.textContent = s.has_openrouter_key ? `Saved (${s.openrouter_key_preview})` : "Not set";
  els.groqKeyBadge.textContent = s.has_groq_key ? `Saved (${s.groq_key_preview})` : "Not set";
  els.anthropicKeyBadge.textContent = s.has_anthropic_key ? `Saved (${s.anthropic_key_preview})` : "Not set";
  els.geminiKeyBadge.textContent = s.has_gemini_key ? `Saved (${s.gemini_key_preview})` : "Not set";
  els.higgsfieldKeyBadge.textContent = s.has_higgsfield_key ? `Saved (${s.higgsfield_key_preview})` : "Not set";
  els.falKeyBadge.textContent = s.has_fal_key ? `Saved (${s.fal_key_preview})` : "Not set";
  els.settingsStorageInfo.textContent = `Notes folder: ${s.notes_dir}`;
  els.settingsDialog.showModal();
}

/* Conversations & Chat */
async function loadConversations(query = "") {
  const url = query.trim()
    ? `/api/conversations?q=${encodeURIComponent(query.trim())}`
    : "/api/conversations";
  const data = await api(url);
  state.conversations = data.conversations || [];
  renderConversationList();
}

function renderConversationList() {
  if (!state.conversations.length) {
    els.conversationList.innerHTML = `<div class="muted-sm" style="padding:8px;">No chats yet.</div>`;
    return;
  }
  els.conversationList.innerHTML = state.conversations
    .map(
      (c) => `
      <div class="conv-item ${c.id === state.activeConversationId ? "active" : ""} ${c.pinned ? "pinned" : ""}" data-id="${esc(c.id)}">
        <button type="button" class="conv-pin" data-pin="${esc(c.id)}" data-pinned="${c.pinned ? "1" : "0"}" title="${c.pinned ? "Unpin chat" : "Pin chat"}" aria-label="Pin chat">${c.pinned ? "&#128204;" : "&#9734;"}</button>
        <span class="conv-title">${esc(c.title)}</span>
        <button type="button" class="conv-del" data-del="${esc(c.id)}" title="Delete chat" aria-label="Delete chat">×</button>
      </div>`
    )
    .join("");
}

async function openConversation(id) {
  state.activeConversationId = id;
  const data = await api(`/api/conversations/${id}/messages`);
  state.messages = data.messages || [];
  els.topbarTitle.textContent = data.conversation.title;
  renderConversationList();
  renderMessages();
  switchView("chat");
}

function startNewChat() {
  state.activeConversationId = null;
  state.messages = [];
  state.pendingAttachments = [];
  renderAttachmentTray();
  els.topbarTitle.textContent = state.settings?.assistant_name || "MoodyAI";
  renderConversationList();
  renderMessages();
  switchView("chat");
  els.chatInput.focus();
}

const MOOD_FACE_PATHS = {
  smile:
    `<circle cx="14" cy="14" r="11" stroke="currentColor" stroke-width="2"/>` +
    `<path d="M9 12.2c.6-.9 1.6-1.4 2.5-.8M16.5 11.4c.9-.6 1.9-.1 2.5.8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>` +
    `<path d="M9.5 17c1.4 2 3 2.8 4.5 2.8s3.1-.8 4.5-2.8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>`,
  thinking:
    `<circle cx="14" cy="14" r="11" stroke="currentColor" stroke-width="2"/>` +
    `<path d="M8.5 9.8l3.5-.6M16 9.8l3.5 1.1" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>` +
    `<circle cx="10.8" cy="12.6" r="1.2" fill="currentColor"/><circle cx="17.8" cy="12.6" r="1.2" fill="currentColor"/>` +
    `<path d="M10.2 18.2c2.2-.8 5.2-.4 7.4-.9" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>`,
  sorrow:
    `<circle cx="14" cy="14" r="11" stroke="currentColor" stroke-width="2"/>` +
    `<path d="M8.4 10.6l3.2-1.2M19.6 10.6l-3.2-1.2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>` +
    `<circle cx="10.5" cy="13.2" r="1.15" fill="currentColor"/><circle cx="17.5" cy="13.2" r="1.15" fill="currentColor"/>` +
    `<path d="M9.6 19.2c1.3-1.8 2.9-2.6 4.4-2.6s3.1.8 4.4 2.6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>`,
  angry:
    `<circle cx="14" cy="14" r="11" stroke="currentColor" stroke-width="2"/>` +
    `<path d="M8.3 9.4l3.8 1.9M19.7 9.4l-3.8 1.9" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>` +
    `<circle cx="10.4" cy="13.4" r="1.2" fill="currentColor"/><circle cx="17.6" cy="13.4" r="1.2" fill="currentColor"/>` +
    `<path d="M9.8 19.2c1.3-1.5 2.7-2.1 4.2-2.1s2.9.6 4.2 2.1" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>`,
  excited:
    `<circle cx="14" cy="14" r="11" stroke="currentColor" stroke-width="2"/>` +
    `<path d="M8.8 12.2c.6-1.4 2.1-1.4 2.7 0M16.5 12.2c.6-1.4 2.1-1.4 2.7 0" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>` +
    `<path d="M9 16.3c1.2 3.1 3 4.2 5 4.2s3.8-1.1 5-4.2z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" fill="currentColor" fill-opacity="0.18"/>`,
  calm:
    `<circle cx="14" cy="14" r="11" stroke="currentColor" stroke-width="2"/>` +
    `<path d="M8.8 12.4c.7.9 2 .9 2.7 0M16.5 12.4c.7.9 2 .9 2.7 0" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/>` +
    `<path d="M11 17.6c1 .8 2 1.2 3 1.2s2-.4 3-1.2" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/>`,
};

function getMoodFaceSvg(expression = "smile", size = 18) {
  const paths = MOOD_FACE_PATHS[expression] || MOOD_FACE_PATHS.smile;
  return `<svg viewBox="0 0 28 28" width="${size}" height="${size}" fill="none">${paths}</svg>`;
}

function moodPresetExpression(moodId) {
  if (moodId === "thinker") return "thinking";
  if (moodId === "creative") return "excited";
  if (moodId === "calm") return "calm";
  return "smile";
}

function detectExpression(text, fallback = "smile") {
  const t = String(text || "").toLowerCase();
  if (!t) return fallback;
  const angryRe = /\b(debate|argue|arguing|argument|angry|mad|furious|disagree|fight|unfair|wrong|terrible|worst|hate|roast|counterargument|critique|rebuttal|contradict|nonsense|outrage|battle|vs\.?|versus)\b|गुस्सा|बहस|झगड़ा|गलत/;
  const sorrowRe = /\b(sad|sorrow|sorry|grief|grieve|heartbreak|heartbroken|lonely|alone|depressed|depression|cry|crying|loss|died|death|hurt|painful|miss them|hopeless|devastated|tragic|deeply|meaning of life|existential|struggling|stressed|overwhelmed|anxious|burnout|regret|afraid)\b|उदास|दुख|दर्द|अकेला|रोना|तनाव/;
  const excitedRe = /\b(congrats|congratulations|awesome|amazing|brilliant|fantastic|yay|woohoo|hooray|haha|lol|lmao|hilarious|love it|celebrate|celebration|victory|won|jackpot|excited|thrilled|incredible|proud of you)\b|वाह|खुश|बधाई|मस्त|शानदार/;
  const calmRe = /\b(calm|breathe|meditate|meditation|mindful|peaceful|relax|serenity|gentle|quiet|grateful|gratitude|sleep|rest)\b|शांत|ध्यान|सुकून/;

  if (angryRe.test(t)) return "angry";
  if (sorrowRe.test(t)) return "sorrow";
  if (excitedRe.test(t)) return "excited";
  if (calmRe.test(t)) return "calm";
  return fallback;
}

function setLiveFace(expression) {
  const expr = MOOD_FACE_PATHS[expression] ? expression : "smile";
  const allCls = ["face-thinking", "face-sorrow", "face-angry", "face-excited", "face-calm"];
  const brandMark = document.querySelector(".brand-mark");
  const welcomeMark = document.querySelector(".welcome-mark");
  if (brandMark) {
    brandMark.classList.remove(...allCls);
    if (expr !== "smile") brandMark.classList.add(`face-${expr}`);
    brandMark.innerHTML = getMoodFaceSvg(expr, 22);
    brandMark.title = `MoodyAI feels: ${expr}`;
  }
  if (welcomeMark) {
    welcomeMark.classList.remove(...allCls);
    if (expr !== "smile") welcomeMark.classList.add(`face-${expr}`);
    welcomeMark.innerHTML = getMoodFaceSvg(expr, 32);
  }
}

function assistantAvatarSvg(expression = "smile") {
  const cls = expression && expression !== "smile" ? ` face-${expression}` : "";
  return `<div class="msg-avatar${cls}" title="${esc(expression)}" aria-hidden="true">${getMoodFaceSvg(expression, 18)}</div>`;
}

function renderMessages() {
  const hasMsgs = state.messages.length > 0;
  els.welcomeScreen.classList.toggle("hidden", hasMsgs);
  els.messagesList.innerHTML = state.messages
    .map((m, idx) => {
      if (m.role === "user") {
        const atts = m.attachments || [];
        const attHtml = atts.length
          ? `<div class="msg-attachments">${atts
              .map((a) =>
                a.kind === "image"
                  ? `<img class="msg-att-img" src="${esc(a.url)}" alt="${esc(a.original_name)}" data-lightbox-url="${esc(a.url)}" data-lightbox-prompt="${esc(a.original_name)}">`
                  : `<a class="msg-att-file" href="${esc(a.url)}" target="_blank" rel="noopener">&#128196; ${esc(a.original_name)}</a>`
              )
              .join("")}</div>`
          : "";
        return `<div class="msg user"><div class="msg-body">${attHtml}${esc(m.content)}</div></div>`;
      }
      const chips = (m.tool_events || [])
        .map((ev) => {
          const isErr = ev.status === "error";
          const dataAttr = ev.filename
            ? `data-open-note="${esc(ev.filename)}"`
            : ev.image_url
            ? `data-open-image="${esc(ev.image_url)}"`
            : "";
          return `<button type="button" class="tool-chip ${isErr ? "error" : ""}" ${dataAttr} title="${esc(ev.detail || ev.label)}">${isErr ? "!" : "&#10003;"} ${esc(ev.label)}</button>`;
        })
        .join("");

      const imgs = (m.images || [])
        .map(
          (img) => `<div class="msg-image-card">
            <img src="${esc(img.url)}" alt="${esc(img.prompt)}" data-lightbox-url="${esc(img.url)}" data-lightbox-prompt="${esc(img.prompt)}">
          </div>`
        )
        .join("");

      const vids = (m.videos || [])
        .map((v) => {
          const live = state.videos.find((item) => item.id === v.id) || v;
          return renderVideoCard(live, true);
        })
        .join("");

      const metaLabel = m.provider && m.provider !== "system"
        ? `${m.provider}${m.model ? ` · ${m.model}` : ""}`
        : m.provider === "system"
        ? "local setup notice"
        : "";

      const isLast = idx === state.messages.length - 1;
      const actionBar = `<div class="msg-actions">
        <button type="button" class="msg-action-btn" data-copy-msg="${idx}">Copy</button>
        <button type="button" class="msg-action-btn" data-speak-msg="${idx}">Read aloud</button>
        ${isLast && state.activeConversationId ? `<button type="button" class="msg-action-btn" data-regen="1">Regenerate</button>` : ""}
        ${metaLabel ? `<span class="msg-meta" style="margin:0 0 0 auto;">${esc(metaLabel)}</span>` : ""}
      </div>`;

      const prevUser = idx > 0 && state.messages[idx - 1]?.role === "user" ? state.messages[idx - 1].content : "";
      const presetExpr = moodPresetExpression(state.settings?.mood);
      const msgExpr = detectExpression(`${prevUser}\n${m.content}`, presetExpr);

      return `<div class="msg assistant">
        ${assistantAvatarSvg(msgExpr)}
        <div class="msg-body">
          ${chips ? `<div class="tool-chips">${chips}</div>` : ""}
          <div class="msg-prose">${renderMarkdown(m.content)}</div>
          ${imgs ? `<div class="msg-images">${imgs}</div>` : ""}
          ${vids ? `<div class="msg-videos">${vids}</div>` : ""}
          ${actionBar}
        </div>
      </div>`;
    })
    .join("");
  els.chatScroll.scrollTop = els.chatScroll.scrollHeight;
}

function renderAttachmentTray() {
  if (!state.pendingAttachments.length) {
    els.attachmentTray.classList.add("hidden");
    els.attachmentTray.innerHTML = "";
    return;
  }
  els.attachmentTray.classList.remove("hidden");
  els.attachmentTray.innerHTML = state.pendingAttachments
    .map(
      (a, i) => `
      <div class="att-chip">
        ${a.kind === "image" ? `<img src="${esc(a.url)}" alt="">` : `<span>&#128196;</span>`}
        <span title="${esc(a.original_name)}">${esc(a.original_name)}</span>
        <button type="button" class="att-remove" data-rm-att="${i}" aria-label="Remove attachment">×</button>
      </div>`
    )
    .join("");
}

async function uploadFiles(fileList) {
  for (const file of Array.from(fileList || [])) {
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await fetch("/api/uploads", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data?.detail || "Upload failed");
      state.pendingAttachments.push(data);
      renderAttachmentTray();
      toast(`Attached ${data.original_name}`, "ok");
    } catch (err) {
      toast(err.message, "error");
    }
  }
}

async function sendMessage(text) {
  const trimmed = text.trim();
  const atts = [...state.pendingAttachments];
  if ((!trimmed && !atts.length) || state.sending) return;
  state.sending = true;
  els.sendBtn.disabled = true;
  els.chatInput.value = "";
  state.pendingAttachments = [];
  renderAttachmentTray();
  autoResizeChatInput();

  // Optimistically show user message + typing indicator
  state.messages.push({
    role: "user",
    content: trimmed || "(Attached files for reference)",
    attachments: atts,
  });
  renderMessages();
  const typingEl = document.createElement("div");
  typingEl.className = "msg assistant";
  typingEl.id = "typingIndicator";
  typingEl.innerHTML = `${assistantAvatarSvg("thinking")}<div class="msg-body"><div class="typing-dots"><span></span><span></span><span></span></div></div>`;
  els.messagesList.appendChild(typingEl);
  els.chatScroll.scrollTop = els.chatScroll.scrollHeight;
  setLiveFace("thinking");

  const modeToSend = state.actionMode;
  setActionMode(null);
  try {
    const res = await api("/api/chat", {
      method: "POST",
      body: JSON.stringify({
        conversation_id: state.activeConversationId,
        message: trimmed,
        mood: els.moodSelect.value,
        attachments: atts,
        conversation_mode: state.conversationMode,
        action_mode: modeToSend,
      }),
    });
    state.activeConversationId = res.conversation.id;
    els.exportChatBtn.classList.remove("hidden");
    els.summarizeChatBtn.classList.remove("hidden");
    state.messages[state.messages.length - 1] = res.user_message;
    state.messages.push(res.assistant_message);
    els.topbarTitle.textContent = res.conversation.title;
    renderMessages();
    await loadConversations(els.chatSearchInput.value);
    await refreshCounts(res.assistant_message.tool_events || []);
    const replyExpr = detectExpression(`${trimmed}\n${res.assistant_message.content}`, moodPresetExpression(state.settings?.mood));
    setLiveFace(replyExpr);
    if (state.conversationMode && res.assistant_message.provider !== "system") {
      speakReplyInConvMode(res.assistant_message.content);
    }
  } catch (err) {
    setLiveFace("sorrow");
    toast(err.message, "error");
    state.messages.pop();
    state.pendingAttachments = atts;
    renderAttachmentTray();
    renderMessages();
  } finally {
    typingEl.remove();
    state.sending = false;
    els.sendBtn.disabled = false;
    els.chatInput.focus();
  }
}

async function refreshCounts(events = []) {
  const [nData, iData, vData, pData] = await Promise.all([
    api("/api/notes"),
    api("/api/images"),
    api("/api/videos"),
    api("/api/prompts"),
  ]);
  state.notes = nData.notes || [];
  state.images = iData.images || [];
  state.videos = vData.videos || [];
  state.prompts = pData.prompts || [];
  els.notesCountBadge.textContent = String(state.notes.length);
  els.imagesCountBadge.textContent = String(state.images.length + state.videos.length);
  els.promptsCountBadge.textContent = String(state.prompts.length);
  if (events.some((e) => e.tool?.includes("note"))) {
    renderNotesList();
  }
  scheduleVideoPolling();
}

/* Conversation Mode & Summarize Chat to File */
function setConvStatus(title, sub, mode = "idle") {
  els.convStatusTitle.textContent = title;
  els.convStatusSub.textContent = sub;
  els.convOrbBtn.classList.toggle("listening", mode === "listening");
  els.convOrbBtn.classList.toggle("speaking", mode === "speaking");
  els.convStopSpeakBtn.classList.toggle("hidden", mode !== "speaking");
}

/* Voices (18 free neural male & female voices via edge-tts + offline browser fallback) */
function populateVoiceSelects() {
  const current = state.settings?.voice_id || "en-US-JennyNeural";
  const multi = state.voices.filter((v) => v.id.includes("Multilingual"));
  const en = state.voices.filter((v) => v.lang?.startsWith("en-") && !v.id.includes("Multilingual"));
  const other = state.voices.filter((v) => !v.lang?.startsWith("en-"));
  const renderGroup = (label, list) =>
    `<optgroup label="${esc(label)}">${list
      .map(
        (v) =>
          `<option value="${esc(v.id)}" ${v.id === current ? "selected" : ""}>${esc(v.name)} (${esc(v.accent)} · ${esc(v.gender)})</option>`
      )
      .join("")}</optgroup>`;
  const html =
    renderGroup(`Multilingual Neural (${multi.length} — any language mix)`, multi) +
    renderGroup(`English Voices (${en.length})`, en) +
    renderGroup(`Native Language Voices (${other.length})`, other);
  els.convVoiceSelect.innerHTML = html;
  els.setVoiceId.innerHTML = html;
}

function getSpeechRecLang() {
  const chosen = state.settings?.speech_lang || "auto";
  if (chosen && chosen !== "auto") return chosen;
  const voice = state.voices.find((v) => v.id === (state.settings?.voice_id || ""));
  if (voice?.lang && !voice.id.includes("Multilingual")) return voice.lang;
  return navigator.language || "en-US";
}

async function loadVoices() {
  const data = await api("/api/voices");
  state.voices = data.voices || [];
  populateVoiceSelects();
}

let speechRunId = 0;
let activeTtsControllers = [];

function stopSpeaking() {
  speechRunId += 1;
  for (const ctrl of activeTtsControllers) {
    try { ctrl.abort(); } catch {}
  }
  activeTtsControllers = [];
  if (state.currentAudio) {
    try {
      state.currentAudio.pause();
      if (state.currentAudio.dataset?.blobUrl) {
        URL.revokeObjectURL(state.currentAudio.dataset.blobUrl);
      }
    } catch {}
    state.currentAudio = null;
  }
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
  state.speaking = false;
  if (state.conversationMode && !state.recording) {
    setConvStatus("Conversation Mode", "Ready — tap the mic or type below", "idle");
  }
}

function _afterSpeechDone(autoListenAfter) {
  state.speaking = false;
  state.currentAudio = null;
  if (state.conversationMode) {
    if (autoListenAfter && els.convAutoListen.checked && !state.sending) {
      startConvListening();
    } else {
      setConvStatus("Conversation Mode", "Ready — tap the mic or type below", "idle");
    }
  }
}

function _splitTextForSpeech(cleanText) {
  // Break text into short natural sentences so playback starts ASAP (first chunk <= ~115 chars)
  const rawSentences = cleanText
    .replace(/\n+/g, ". ")
    .split(/(?<=[.!?।。！？؟])\s+/)
    .map((s) => s.trim())
    .filter(Boolean);
  if (!rawSentences.length) return [cleanText];

  const chunks = [];
  for (const sentence of rawSentences) {
    const maxLen = chunks.length === 0 ? 115 : 220;
    if (sentence.length <= maxLen) {
      if (chunks.length > 0 && (chunks[chunks.length - 1].length + 1 + sentence.length) <= maxLen) {
        chunks[chunks.length - 1] += " " + sentence;
      } else {
        chunks.push(sentence);
      }
    } else {
      // Split very long sentence on commas/semicolons
      const subParts = sentence.split(/(?<=[,;:،؛])\s+/);
      let buf = "";
      for (const p of subParts) {
        if (!buf) {
          buf = p;
        } else if (buf.length + 1 + p.length <= maxLen) {
          buf += " " + p;
        } else {
          chunks.push(buf);
          buf = p;
        }
      }
      if (buf) chunks.push(buf);
    }
  }
  return chunks.length ? chunks : [cleanText];
}

function _pickBrowserFallbackVoice(cleanText, chosenLang) {
  const voices = window.speechSynthesis?.getVoices?.() || [];
  if (!voices.length) return null;
  let target = chosenLang && chosenLang !== "auto" ? chosenLang.split("-")[0].toLowerCase() : null;
  if (/[\u0900-\u097F]/.test(cleanText)) target = "hi";
  else if (/[\u0980-\u09FF]/.test(cleanText)) target = "bn";
  else if (/[\u0B80-\u0BFF]/.test(cleanText)) target = "ta";
  else if (/[\u3040-\u30FF]/.test(cleanText)) target = "ja";
  else if (/[\uAC00-\uD7AF]/.test(cleanText)) target = "ko";
  else if (/[\u4E00-\u9FFF]/.test(cleanText)) target = "zh";
  else if (/[\u0400-\u04FF]/.test(cleanText)) target = "ru";
  else if (/[\u0600-\u06FF]/.test(cleanText)) target = /[ٹڈڑںےھپچژگ]/.test(cleanText) ? "ur" : "ar";
  if (target) {
    const match = voices.find((v) => v.lang.toLowerCase().startsWith(target));
    if (match) return match;
  }
  return voices.find((v) => v.lang.toLowerCase().startsWith("en")) || voices[0];
}

function _speakBrowserFallback(cleanText, autoListenAfter, chosenLang = "auto") {
  if (!("speechSynthesis" in window)) {
    _afterSpeechDone(false);
    return;
  }
  window.speechSynthesis.cancel();
  if (state.conversationMode) {
    setConvStatus("Speaking…", "Using instant browser voice — tap Stop to interrupt", "speaking");
  }
  const utter = new SpeechSynthesisUtterance(cleanText);
  const v = _pickBrowserFallbackVoice(cleanText, chosenLang);
  if (v) {
    utter.voice = v;
    utter.lang = v.lang;
  }
  utter.rate = Number(state.settings?.voice_rate ?? 1.0);
  utter.onend = () => _afterSpeechDone(autoListenAfter);
  utter.onerror = () => _afterSpeechDone(false);
  window.speechSynthesis.speak(utter);
}

async function _fetchTtsBlob(chunkText, { voiceId, rate, pitch, lang, timeoutMs = 4500 }) {
  const ctrl = new AbortController();
  activeTtsControllers.push(ctrl);
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch("/api/tts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: ctrl.signal,
      body: JSON.stringify({
        text: chunkText,
        voice_id: voiceId,
        rate,
        pitch,
        lang,
      }),
    });
    if (!res.ok) throw new Error(`TTS HTTP ${res.status}`);
    return await res.blob();
  } finally {
    clearTimeout(timer);
    activeTtsControllers = activeTtsControllers.filter((c) => c !== ctrl);
  }
}

function _playBlob(blob, runId) {
  return new Promise((resolve, reject) => {
    if (runId !== speechRunId) return resolve(false);
    const blobUrl = URL.createObjectURL(blob);
    const audio = new Audio(blobUrl);
    audio.dataset.blobUrl = blobUrl;
    state.currentAudio = audio;
    const cleanup = () => {
      try { URL.revokeObjectURL(blobUrl); } catch {}
      if (state.currentAudio === audio) state.currentAudio = null;
    };
    audio.onended = () => { cleanup(); resolve(true); };
    audio.onerror = () => { cleanup(); reject(new Error("Audio playback failed")); };
    audio.play().catch((err) => { cleanup(); reject(err); });
  });
}

async function speakText(rawText, { voiceId = null, autoListenAfter = false, rate = null, pitch = null } = {}) {
  stopSpeaking();
  const myRun = speechRunId;
  const clean = String(rawText || "")
    .replace(/```[\s\S]*?```/g, " (code block shown on screen) ")
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/[#*_`>]/g, "")
    .trim();
  if (!clean) return;

  const chosenVoice = voiceId || state.settings?.voice_id || "en-US-JennyNeural";
  const chosenRate = rate ?? Number(state.settings?.voice_rate ?? 1.0);
  const chosenPitch = pitch ?? Number(state.settings?.voice_pitch ?? 0);
  const chosenLang = state.settings?.speech_lang || "auto";
  const chunks = _splitTextForSpeech(clean);

  state.speaking = true;
  if (state.conversationMode) {
    setConvStatus("Preparing voice…", "Starting playback right away", "speaking");
  }

  // Prefetch chunk 0 immediately with a tight 4.5s timeout so it NEVER hangs 30s!
  const fetchOpts = { voiceId: chosenVoice, rate: chosenRate, pitch: chosenPitch, lang: chosenLang, timeoutMs: 4500 };
  let nextPromise = _fetchTtsBlob(chunks[0], fetchOpts);

  try {
    for (let i = 0; i < chunks.length; i++) {
      if (myRun !== speechRunId) return;
      const blob = await nextPromise;
      if (myRun !== speechRunId) return;

      // Start prefetching chunk i+1 in parallel WHILE chunk i plays!
      if (i + 1 < chunks.length) {
        nextPromise = _fetchTtsBlob(chunks[i + 1], { ...fetchOpts, timeoutMs: 8000 });
      }
      if (state.conversationMode && i === 0) {
        setConvStatus("Speaking…", "Tap Stop voice or start typing to jump in", "speaking");
      }
      await _playBlob(blob, myRun);
    }
    if (myRun === speechRunId) _afterSpeechDone(autoListenAfter);
  } catch {
    if (myRun !== speechRunId) return;
    // Instant fallback to built-in browser voice if edge-tts times out or errors
    _speakBrowserFallback(clean, autoListenAfter, chosenLang);
  }
}

function speakReplyInConvMode(rawText) {
  speakText(rawText, { autoListenAfter: true });
}

function formatTranscript(rawText) {
  let s = String(rawText || "").replace(/\s+/g, " ").trim();
  if (!s) return "";

  // Convert common spoken punctuation commands
  s = s
    .replace(/\s+\b(question mark)\b/gi, "?")
    .replace(/\s+\b(exclamation mark|exclamation point)\b/gi, "!")
    .replace(/\s+\b(full stop|period)\b/gi, ".")
    .replace(/\s+\b(comma)\b/gi, ",")
    .replace(/\s+\b(new line|newline)\b/gi, "\n")
    .replace(/\s+([,.;:!?।])/g, "$1");

  // Capitalize standalone English "i" and contractions
  s = s.replace(/(^|[\s("'])i(?=(['’][a-z]+)?([\s,.;:!?)"']|$))/g, "$1I");

  // Capitalize first letter of string and after sentence-ending punctuation
  s = s.replace(/(^|[.!?।\n]\s*)([a-z\u00C0-\u024F])/g, (_, prefix, ch) => prefix + ch.toUpperCase());

  // Add smart trailing punctuation if missing
  if (!/[.!?।。！？؟…]$/.test(s)) {
    const isDevanagari = /[\u0900-\u097F]/.test(s);
    const isQuestion =
      /^(what|what's|whats|why|how|when|where|who|who's|which|whose|whom|can|could|would|should|is|are|am|was|were|do|does|did|will|won't|have|has|had|may|might|shall)\b/i.test(s) ||
      /\b(right|isn't it|don't you|can you|could you|would you|will you|do you|are you)\s*$/i.test(s) ||
      /^(क्या|कब|कहाँ|कहां|कैसे|क्यों|कौन|किस|कितना|कितने|कितनी)\b/.test(s) ||
      /(क्या|है न|है ना|हैं ना)\s*$/.test(s) ||
      /^(qué|que|cómo|como|dónde|donde|cuándo|cuando|por qué|quién|quien|cuál)\b/i.test(s) ||
      /^(comment|pourquoi|quand|où|ou|qui|quel|quelle|est-ce que)\b/i.test(s);
    if (isQuestion) {
      s += "?";
    } else if (isDevanagari) {
      s += "।";
    } else {
      s += ".";
    }
  }
  return s;
}

async function polishVoiceTranscript(rawText) {
  const local = formatTranscript(rawText);
  if (!local) return "";
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 4000);
    const res = await fetch("/api/voice/punctuate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: ctrl.signal,
      body: JSON.stringify({
        text: rawText,
        lang: state.settings?.speech_lang || "auto",
      }),
    });
    clearTimeout(timer);
    if (!res.ok) return local;
    const data = await res.json();
    const polished = String(data?.text || "").trim();
    return polished ? formatTranscript(polished) : local;
  } catch {
    return local;
  }
}

function startConvListening() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    toast("Voice recognition isn't supported in this browser (try Chrome/Edge).", "error");
    setConvStatus("Text only here", "Voice input needs Chrome or Edge — typing still works!", "idle");
    return;
  }
  stopSpeaking();
  if (state.recording && state.recognition) {
    state.recognition.stop();
    return;
  }
  const rec = new SR();
  rec.lang = getSpeechRecLang();
  rec.interimResults = false;
  state.recognition = rec;
  state.recording = true;
  setConvStatus("Listening…", "Speak naturally — I'll add punctuation & reply when you pause", "listening");
  rec.onresult = async (ev) => {
    const raw = (ev.results?.[0]?.[0]?.transcript || "").trim();
    if (!raw) return;
    setConvStatus("Formatting…", "Adding punctuation & capitalization", "idle");
    const polished = await polishVoiceTranscript(raw);
    if (polished) sendMessage(polished);
  };
  rec.onend = () => {
    state.recording = false;
    if (state.conversationMode && !state.speaking && !state.sending) {
      setConvStatus("Conversation Mode", "Ready — tap the mic or type below", "idle");
    }
  };
  rec.onerror = (ev) => {
    state.recording = false;
    if (ev.error !== "no-speech" && ev.error !== "aborted") {
      toast(`Mic error: ${ev.error}`, "error");
    }
    if (state.conversationMode && !state.speaking) {
      setConvStatus("Conversation Mode", "Tap the mic or type below", "idle");
    }
  };
  rec.start();
}

function toggleConversationMode(force) {
  const next = typeof force === "boolean" ? force : !state.conversationMode;
  state.conversationMode = next;
  els.convModeBtn.classList.toggle("active", next);
  els.convModeBar.classList.toggle("hidden", !next);
  els.convModeBtnLabel.textContent = next ? "Talk: ON" : "Talk Mode";
  if (next) {
    switchView("chat");
    setConvStatus("Conversation Mode", "Casual voice & text chat — tap the mic or type below", "idle");
    toast("Conversation Mode on — talk or type casually!", "ok");
  } else {
    stopSpeaking();
    if (state.recording && state.recognition) state.recognition.stop();
    toast("Exited Conversation Mode");
  }
}

async function summarizeActiveChat() {
  if (!state.activeConversationId) {
    toast("Start a chat first before summarizing.", "error");
    return;
  }
  const btns = [els.summarizeChatBtn, els.convSummarizeBtn];
  btns.forEach((b) => (b.disabled = true));
  const prevLabel = els.convSummarizeBtn.textContent;
  els.convSummarizeBtn.textContent = "Saving…";
  try {
    const note = await api(`/api/conversations/${encodeURIComponent(state.activeConversationId)}/summarize`, {
      method: "POST",
    });
    toast(`Summary saved to notes/${note.filename}`, "ok");
    await refreshCounts();
    switchView("notes");
    await openNote(note.filename);
  } catch (err) {
    toast(err.message, "error");
  } finally {
    btns.forEach((b) => (b.disabled = false));
    els.convSummarizeBtn.textContent = prevLabel;
  }
}

/* Prompts Library */
async function loadPrompts() {
  const data = await api("/api/prompts");
  state.prompts = data.prompts || [];
  els.promptsCountBadge.textContent = String(state.prompts.length);
  renderPromptGrid();
}

function renderPromptGrid() {
  if (!state.prompts.length) {
    els.promptGrid.innerHTML = `<div class="muted-sm">No templates yet. Create your first reusable prompt above!</div>`;
    return;
  }
  els.promptGrid.innerHTML = state.prompts
    .map(
      (p) => `
      <div class="prompt-card">
        <div class="prompt-card-top">
          <span class="prompt-card-title">${esc(p.title)}</span>
          <span class="tag-pill">${esc(p.category)}</span>
        </div>
        <div class="prompt-card-body">${esc(p.prompt)}</div>
        <div class="gallery-actions">
          <button type="button" class="btn btn-primary btn-sm" data-use-prompt="${esc(p.id)}">Use in chat</button>
          <button type="button" class="btn btn-danger btn-sm" data-del-prompt="${esc(p.id)}">Delete</button>
        </div>
      </div>`
    )
    .join("");
}

function autoResizeChatInput() {
  els.chatInput.style.height = "auto";
  els.chatInput.style.height = `${Math.min(els.chatInput.scrollHeight, 180)}px`;
}

/* Notes */
async function loadNotes(query = "") {
  const url = query.trim()
    ? `/api/notes/search?q=${encodeURIComponent(query.trim())}`
    : "/api/notes";
  const data = await api(url);
  state.notes = data.notes || [];
  if (!query.trim()) {
    els.notesCountBadge.textContent = String(state.notes.length);
  }
  renderNotesList();
}

function renderNotesList() {
  if (!state.notes.length) {
    els.notesList.innerHTML = `<div class="muted-sm" style="padding:12px;">No notes found yet. Click <strong>+ New</strong> or ask MoodyAI to create one!</div>`;
    return;
  }
  els.notesList.innerHTML = state.notes
    .map(
      (n) => `
      <div class="note-card ${n.filename === state.activeNoteFilename ? "active" : ""}" data-filename="${esc(n.filename)}">
        <div class="note-card-title">${esc(n.title)}</div>
        <div class="note-card-snippet">${esc(n.snippet || "Empty note")}</div>
        ${(n.tags || []).length ? `<div class="note-card-tags">${n.tags.map((t) => `<span class="tag-pill">#${esc(t)}</span>`).join("")}</div>` : ""}
      </div>`
    )
    .join("");
}

async function openNote(filename) {
  try {
    const note = await api(`/api/notes/${encodeURIComponent(filename)}`);
    state.activeNoteFilename = note.filename;
    els.notesEmpty.classList.add("hidden");
    els.notesForm.classList.remove("hidden");
    els.noteTitleInput.value = note.title;
    els.noteContentInput.value = note.content;
    els.noteMeta.textContent = `File: notes/${note.filename} · ${note.size_bytes} bytes`;
    els.deleteNoteBtn.classList.remove("hidden");
    els.askAboutNoteBtn.classList.remove("hidden");
    renderNotesList();
  } catch (err) {
    toast(err.message, "error");
  }
}

function newNoteDraft() {
  state.activeNoteFilename = null;
  els.notesEmpty.classList.add("hidden");
  els.notesForm.classList.remove("hidden");
  els.noteTitleInput.value = "";
  els.noteContentInput.value = "";
  els.noteMeta.textContent = "Unsaved local note — will be written to notes/";
  els.deleteNoteBtn.classList.add("hidden");
  els.askAboutNoteBtn.classList.add("hidden");
  els.noteTitleInput.focus();
  renderNotesList();
}

async function saveCurrentNote() {
  const title = els.noteTitleInput.value.trim();
  const content = els.noteContentInput.value;
  if (!state.activeNoteFilename) {
    if (!title) {
      toast("Please give your note a title.", "error");
      return;
    }
    const created = await api("/api/notes", {
      method: "POST",
      body: JSON.stringify({ title, content }),
    });
    state.activeNoteFilename = created.filename;
    toast("Note saved locally", "ok");
    await loadNotes(els.notesSearchInput.value);
    await openNote(created.filename);
  } else {
    await api(`/api/notes/${encodeURIComponent(state.activeNoteFilename)}`, {
      method: "PUT",
      body: JSON.stringify({ content, mode: "replace" }),
    });
    toast("Note updated", "ok");
    await loadNotes(els.notesSearchInput.value);
    await openNote(state.activeNoteFilename);
  }
}

/* Studio / Images & Videos */
async function loadImages() {
  const data = await api("/api/images");
  state.images = data.images || [];
  els.imagesCountBadge.textContent = String(state.images.length + state.videos.length);
  renderGallery();
}

function renderVideoCard(v, inline = false) {
  const status = (v.status || "queued").toLowerCase();
  const isDone = status === "completed" && v.url;
  const isFail = status === "failed" || status === "cancelled";
  const statusCls = isDone ? "completed" : isFail ? "failed" : "";
  const media = isDone
    ? `<video src="${esc(v.url)}" controls preload="metadata"></video>`
    : `<div class="video-pending">
        <span class="video-status-pill ${statusCls}">${esc(status)}</span>
        <span>${isFail ? esc(v.error || "Generation failed.") : "Higgsfield is rendering your clip…"}</span>
      </div>`;
  const actions = inline
    ? isDone
      ? `<div class="gallery-actions"><a class="btn btn-ghost btn-sm" href="${esc(v.url)}" download="${esc(v.filename || "video.mp4")}">Download MP4</a></div>`
      : ""
    : `<div class="gallery-actions">
        ${isDone ? `<a class="btn btn-ghost btn-sm" href="${esc(v.url)}" download="${esc(v.filename || "video.mp4")}">Download</a>` : `<span class="muted-sm">${esc(v.duration || 5)}s &middot; ${esc(v.resolution || "720p")}</span>`}
        <button type="button" class="btn btn-danger btn-sm" data-del-vid="${esc(v.id)}">Delete</button>
      </div>`;
  return `<div class="video-card">
    ${media}
    <div class="gallery-card-body">
      <div class="gallery-prompt" title="${esc(v.prompt)}">${esc(v.prompt)}</div>
      ${actions}
    </div>
  </div>`;
}

async function loadVideos() {
  const data = await api("/api/videos");
  state.videos = data.videos || [];
  els.imagesCountBadge.textContent = String(state.images.length + state.videos.length);
  renderVideoGrid();
  scheduleVideoPolling();
}

function renderVideoGrid() {
  if (!state.videos.length) {
    els.videoGrid.innerHTML = `<div class="muted-sm">No generated videos yet. Add your official Higgsfield API key in Settings and generate a clip above!</div>`;
    return;
  }
  els.videoGrid.innerHTML = state.videos.map((v) => renderVideoCard(v, false)).join("");
}

function hasPendingVideos() {
  return state.videos.some((v) => {
    const s = (v.status || "").toLowerCase();
    return s !== "completed" && s !== "failed" && s !== "cancelled";
  });
}

function scheduleVideoPolling() {
  if (state.videoPollTimer) {
    clearTimeout(state.videoPollTimer);
    state.videoPollTimer = null;
  }
  if (!hasPendingVideos()) return;
  state.videoPollTimer = setTimeout(async () => {
    const pending = state.videos.filter((v) => {
      const s = (v.status || "").toLowerCase();
      return s !== "completed" && s !== "failed" && s !== "cancelled";
    });
    let changed = false;
    for (const job of pending) {
      try {
        const updated = await api(`/api/videos/${encodeURIComponent(job.id)}/status`);
        const idx = state.videos.findIndex((x) => x.id === job.id);
        if (idx >= 0) {
          if (state.videos[idx].status !== updated.status || state.videos[idx].url !== updated.url) {
            changed = true;
            if (updated.status === "completed" && updated.url) {
              toast("Higgsfield video ready & saved locally!", "ok");
            }
          }
          state.videos[idx] = updated;
        }
      } catch {
        // Keep polling gently if transient
      }
    }
    if (changed) {
      renderVideoGrid();
      if (state.activeView === "chat") renderMessages();
    }
    scheduleVideoPolling();
  }, 4500);
}

function switchStudioMode(mode) {
  state.studioMode = mode;
  document.querySelectorAll(".mode-tab").forEach((b) => {
    b.classList.toggle("active", b.dataset.studioMode === mode);
  });
  const isVideo = mode === "video";
  els.videoOpts.classList.toggle("hidden", !isVideo);
  els.studioRefRow.classList.toggle("hidden", isVideo);
  els.galleryGrid.classList.toggle("hidden", isVideo);
  els.videoGrid.classList.toggle("hidden", !isVideo);
  els.studioGenBtn.textContent = isVideo ? "Generate video" : "Generate image";
  els.studioPrompt.placeholder = isVideo
    ? "Describe the video clip… (subject, motion, camera angle, lighting)"
    : "Describe the image you'd like to create… (subject, mood, lighting, style)";
  els.studioSubText.textContent = isVideo
    ? "Uses Higgsfield AI's official API. Finished MP4 clips download straight into generated_videos/."
    : "Uses Google's official Gemini API. Every image saves strictly into generated_images/.";
}

function renderGallery() {
  if (!state.images.length) {
    els.galleryGrid.innerHTML = `<div class="muted-sm">No generated images yet. Add your official Gemini API key in Settings and create something above!</div>`;
    return;
  }
  els.galleryGrid.innerHTML = state.images
    .map(
      (img) => `
      <div class="gallery-card">
        <img src="${esc(img.url)}" alt="${esc(img.prompt)}" data-lightbox-url="${esc(img.url)}" data-lightbox-prompt="${esc(img.prompt)}">
        <div class="gallery-card-body">
          <div class="gallery-prompt" title="${esc(img.prompt)}">${esc(img.prompt)}</div>
          <div class="gallery-actions">
            <a class="btn btn-ghost btn-sm" href="${esc(img.url)}" download="${esc(img.filename)}">Download</a>
            <button type="button" class="btn btn-danger btn-sm" data-del-img="${esc(img.id)}">Delete</button>
          </div>
        </div>
      </div>`
    )
    .join("");
}

function openLightbox(url, prompt) {
  els.lightboxImg.src = url;
  els.lightboxPrompt.textContent = prompt || "";
  els.lightboxDownload.href = url;
  els.lightboxDialog.showModal();
}

/* Wire Events */
const ACTION_MODE_META = {
  search: { btn: "chipSearchBtn", placeholder: "Web search mode ON — type what you want to search for…" },
  note: { btn: "chipNoteBtn", placeholder: "Note mode ON — type the note you want me to save or update…" },
  image: { btn: "chipImageBtn", placeholder: "Image mode ON — describe the image you'd like me to generate…" },
  video: { btn: "chipVideoBtn", placeholder: "Video mode ON — describe the video clip you'd like me to generate…" },
};
const DEFAULT_CHAT_PLACEHOLDER = "Message MoodyAI… Attach or paste images/files, or press Enter to send";

function setActionMode(mode) {
  state.actionMode = mode && ACTION_MODE_META[mode] ? mode : null;
  for (const [key, meta] of Object.entries(ACTION_MODE_META)) {
    const el = els[meta.btn];
    if (el) el.classList.toggle("active", state.actionMode === key);
  }
  els.chatInput.placeholder = state.actionMode
    ? ACTION_MODE_META[state.actionMode].placeholder
    : DEFAULT_CHAT_PLACEHOLDER;
}

function toggleActionMode(mode) {
  const next = state.actionMode === mode ? null : mode;
  setActionMode(next);
  els.chatInput.focus();
  if (next) {
    const names = { search: "Web search", note: "Note", image: "Image", video: "Video" };
    toast(`${names[next]} mode enabled — enter your prompt`);
  }
}

function bindEvents() {
  els.openSidebarBtn.addEventListener("click", () => els.sidebar.classList.add("open"));
  els.closeSidebarBtn.addEventListener("click", () => els.sidebar.classList.remove("open"));

  els.newChatBtn.addEventListener("click", startNewChat);
  document.querySelectorAll(".nav-tab").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  els.themeToggleBtn.addEventListener("click", () => {
    clearCustomBg();
    const cur = document.documentElement.getAttribute("data-theme") || "dark";
    applyTheme(cur === "dark" ? "light" : "dark");
  });

  els.pastelBgSwatches.addEventListener("click", (e) => {
    const btn = e.target.closest(".bg-swatch");
    if (!btn) return;
    applyCustomBg(btn.dataset.bg);
    toast(`Background: ${btn.textContent.trim()}`);
  });

  els.customBgInput.addEventListener("input", () => {
    applyCustomBg(els.customBgInput.value);
  });

  els.resetBgBtn.addEventListener("click", () => {
    clearCustomBg();
    toast("Background reset to theme default");
  });

  els.paletteQuickBtn.addEventListener("click", () => {
    openSettingsModal();
    els.paletteSwatches.scrollIntoView({ behavior: "smooth", block: "center" });
  });

  els.paletteSwatches.addEventListener("click", (e) => {
    const btn = e.target.closest(".swatch-btn");
    if (!btn) return;
    const key = btn.dataset.palette;
    if (PALETTES[key]) {
      applyAccentColor(PALETTES[key], key);
      toast(`Color theme: ${btn.textContent.trim()}`);
    }
  });

  els.customAccentInput.addEventListener("input", () => {
    applyAccentColor(els.customAccentInput.value, "");
  });

  els.surfaceToneSelect.addEventListener("change", () => {
    clearCustomBg();
    applySurfaceTone(els.surfaceToneSelect.value);
  });

  els.openSettingsBtn.addEventListener("click", openSettingsModal);
  els.bannerSettingsBtn.addEventListener("click", openSettingsModal);
  els.privacyPill.addEventListener("click", openSettingsModal);
  els.closeSettingsBtn.addEventListener("click", () => els.settingsDialog.close());
  els.cancelSettingsBtn.addEventListener("click", () => els.settingsDialog.close());

  els.setTemperature.addEventListener("input", () => {
    els.tempValueLabel.textContent = els.setTemperature.value;
  });
  els.setVoiceRate.addEventListener("input", () => {
    els.voiceRateLabel.textContent = `${Number(els.setVoiceRate.value).toFixed(2).replace(/\.00$/, ".0")}×`;
  });
  els.setVoicePitch.addEventListener("input", () => {
    els.voicePitchLabel.textContent = `${els.setVoicePitch.value} Hz`;
  });
  els.setTestVoiceBtn.addEventListener("click", () => {
    const v = state.voices.find((x) => x.id === els.setVoiceId.value);
    const sample = v
      ? `Hey! I'm ${v.name}. This is how I'll sound when we chat inside MoodyAI.`
      : "Hey! This is how MoodyAI sounds.";
    speakText(sample, {
      voiceId: els.setVoiceId.value,
      rate: Number(els.setVoiceRate.value),
      pitch: Number(els.setVoicePitch.value),
    });
  });
  els.convLangSelect.addEventListener("change", async () => {
    const lang = els.convLangSelect.value;
    state.settings = await api("/api/settings", {
      method: "POST",
      body: JSON.stringify({ speech_lang: lang }),
    });
    els.setSpeechLang.value = lang;
    toast(`Language: ${els.convLangSelect.selectedOptions[0].textContent}`);
  });
  els.convVoiceSelect.addEventListener("change", async () => {
    const voiceId = els.convVoiceSelect.value;
    state.settings = await api("/api/settings", {
      method: "POST",
      body: JSON.stringify({ voice_id: voiceId }),
    });
    els.setVoiceId.value = voiceId;
    const v = state.voices.find((x) => x.id === voiceId);
    if (v) toast(`Voice switched to ${v.name} (${v.gender})`);
  });
  els.convTestVoiceBtn.addEventListener("click", () => {
    const v = state.voices.find((x) => x.id === els.convVoiceSelect.value);
    speakText(
      v ? `Hi there! I'm ${v.name}, ready to chat.` : "Hi there, I'm ready to chat.",
      { voiceId: els.convVoiceSelect.value }
    );
  });

  els.detectOllamaBtn.addEventListener("click", async () => {
    els.ollamaStatusText.textContent = "Checking local Ollama…";
    try {
      const url = encodeURIComponent(els.setOllamaUrl.value.trim());
      const res = await api(`/api/ollama/models?base_url=${url}`);
      if (!res.available) {
        els.ollamaStatusText.textContent = `Ollama not reachable (${res.error || "not running"}).`;
        return;
      }
      els.ollamaModelsList.innerHTML = res.models.map((m) => `<option value="${esc(m)}"></option>`).join("");
      els.ollamaStatusText.textContent = res.models.length
        ? `Found ${res.models.length} local model(s): ${res.models.join(", ")}`
        : "Ollama is running, no models pulled yet. Try: ollama pull qwen2.5:3b";
      if (res.models.length && !els.setOllamaModel.value) {
        els.setOllamaModel.value = res.models[0];
      }
    } catch (err) {
      els.ollamaStatusText.textContent = err.message;
    }
  });

  els.settingsForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      strict_offline: els.setStrictOffline.checked,
      web_search_enabled: els.setWebSearch.checked,
      provider: els.setProvider.value,
      assistant_name: els.setAssistantName.value.trim() || "MoodyAI",
      custom_instructions: els.setCustomInstructions.value,
      temperature: parseFloat(els.setTemperature.value),
      voice_id: els.setVoiceId.value || "en-US-JennyNeural",
      speech_lang: els.setSpeechLang.value || "auto",
      voice_rate: parseFloat(els.setVoiceRate.value),
      voice_pitch: parseInt(els.setVoicePitch.value, 10),
      ollama_base_url: els.setOllamaUrl.value.trim(),
      ollama_model: els.setOllamaModel.value.trim(),
      openai_model: els.setOpenaiModel.value.trim(),
      openrouter_model: els.setOpenrouterModel.value.trim(),
      groq_model: els.setGroqModel.value.trim(),
      anthropic_model: els.setAnthropicModel.value.trim(),
      gemini_chat_model: els.setGeminiChatModel.value.trim(),
      gemini_image_model: els.setGeminiImageModel.value.trim(),
      higgsfield_video_model: els.setHiggsfieldVideoModel.value.trim(),
      fal_video_model: els.setFalVideoModel.value.trim(),
    };
    if (els.setOpenaiKey.value.trim()) payload.openai_api_key = els.setOpenaiKey.value.trim();
    if (els.setOpenrouterKey.value.trim()) payload.openrouter_api_key = els.setOpenrouterKey.value.trim();
    if (els.setGroqKey.value.trim()) payload.groq_api_key = els.setGroqKey.value.trim();
    if (els.setAnthropicKey.value.trim()) payload.anthropic_api_key = els.setAnthropicKey.value.trim();
    if (els.setGeminiKey.value.trim()) payload.gemini_api_key = els.setGeminiKey.value.trim();
    if (els.setHiggsfieldKey.value.trim()) payload.higgsfield_api_key = els.setHiggsfieldKey.value.trim();
    if (els.setFalKey.value.trim()) payload.fal_key = els.setFalKey.value.trim();

    try {
      state.settings = await api("/api/settings", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      renderSettingsUI();
      els.settingsDialog.close();
      toast("Settings saved locally", "ok");
    } catch (err) {
      toast(err.message, "error");
    }
  });

  els.moodSelect.addEventListener("change", async () => {
    try {
      state.settings = await api("/api/settings", {
        method: "POST",
        body: JSON.stringify({ mood: els.moodSelect.value }),
      });
      setLiveFace(moodPresetExpression(els.moodSelect.value));
      toast(`Switched to ${els.moodSelect.selectedOptions[0].textContent}`);
    } catch (err) {
      toast(err.message, "error");
    }
  });

  // Conversation list delegation + search + export
  let chatSearchTimer;
  els.chatSearchInput.addEventListener("input", () => {
    clearTimeout(chatSearchTimer);
    chatSearchTimer = setTimeout(() => loadConversations(els.chatSearchInput.value), 160);
  });

  els.exportChatBtn.addEventListener("click", () => {
    if (!state.activeConversationId) return;
    window.location.href = `/api/conversations/${encodeURIComponent(state.activeConversationId)}/export?format=md`;
  });
  els.convModeBtn.addEventListener("click", () => toggleConversationMode());
  els.convExitBtn.addEventListener("click", () => toggleConversationMode(false));
  els.convOrbBtn.addEventListener("click", () => {
    if (state.speaking) {
      stopSpeaking();
    } else {
      startConvListening();
    }
  });
  els.convStopSpeakBtn.addEventListener("click", stopSpeaking);
  els.summarizeChatBtn.addEventListener("click", summarizeActiveChat);
  els.convSummarizeBtn.addEventListener("click", summarizeActiveChat);

  els.conversationList.addEventListener("click", async (e) => {
    const pinBtn = e.target.closest("[data-pin]");
    if (pinBtn) {
      e.stopPropagation();
      const id = pinBtn.dataset.pin;
      const nextPinned = pinBtn.dataset.pinned !== "1";
      await api(`/api/conversations/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ pinned: nextPinned }),
      });
      await loadConversations(els.chatSearchInput.value);
      return;
    }
    const delBtn = e.target.closest("[data-del]");
    if (delBtn) {
      e.stopPropagation();
      const id = delBtn.dataset.del;
      await api(`/api/conversations/${id}`, { method: "DELETE" });
      if (state.activeConversationId === id) startNewChat();
      await loadConversations(els.chatSearchInput.value);
      return;
    }
    const item = e.target.closest(".conv-item");
    if (item) openConversation(item.dataset.id);
  });

  // Starter cards
  document.querySelectorAll(".starter-card").forEach((card) => {
    card.addEventListener("click", () => sendMessage(card.dataset.prompt));
  });

  // Composer
  els.chatInput.addEventListener("input", autoResizeChatInput);
  els.chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage(els.chatInput.value);
    }
  });
  els.chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    sendMessage(els.chatInput.value);
  });

  els.attachBtn.addEventListener("click", () => els.fileAttachInput.click());
  els.fileAttachInput.addEventListener("change", () => {
    if (els.fileAttachInput.files?.length) uploadFiles(els.fileAttachInput.files);
    els.fileAttachInput.value = "";
  });
  els.attachmentTray.addEventListener("click", (e) => {
    const rm = e.target.closest("[data-rm-att]");
    if (rm) {
      state.pendingAttachments.splice(Number(rm.dataset.rmAtt), 1);
      renderAttachmentTray();
    }
  });

  // Drag & drop files onto composer
  ["dragenter", "dragover"].forEach((evt) => {
    els.composerDropZone.addEventListener(evt, (e) => {
      e.preventDefault();
      els.composerDropZone.classList.add("drag-over");
    });
  });
  ["dragleave", "drop"].forEach((evt) => {
    els.composerDropZone.addEventListener(evt, (e) => {
      e.preventDefault();
      els.composerDropZone.classList.remove("drag-over");
    });
  });
  els.composerDropZone.addEventListener("drop", (e) => {
    if (e.dataTransfer?.files?.length) uploadFiles(e.dataTransfer.files);
  });

  // Paste screenshots/images directly from clipboard
  els.chatInput.addEventListener("paste", (e) => {
    const files = Array.from(e.clipboardData?.files || []);
    if (files.length) {
      e.preventDefault();
      uploadFiles(files);
    }
  });

  // Free browser Voice Input (Web Speech API)
  els.voiceBtn.addEventListener("click", () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      toast("Voice input isn't supported in this browser (try Chrome or Edge).", "error");
      return;
    }
    if (state.recording && state.recognition) {
      state.recognition.stop();
      return;
    }
    const rec = new SR();
    rec.lang = getSpeechRecLang();
    rec.interimResults = false;
    state.recognition = rec;
    state.recording = true;
    els.voiceBtn.classList.add("recording");
    els.voiceBtn.textContent = "Listening…";
    rec.onresult = async (ev) => {
      const raw = (ev.results?.[0]?.[0]?.transcript || "").trim();
      if (!raw) return;
      // Show instant formatted text right away, then upgrade silently with AI punctuation polish
      const base = els.chatInput.value.trim();
      const instant = formatTranscript(raw);
      els.chatInput.value = (base ? base + " " : "") + instant;
      autoResizeChatInput();
      const polished = await polishVoiceTranscript(raw);
      if (polished && polished !== instant) {
        els.chatInput.value = (base ? base + " " : "") + polished;
        autoResizeChatInput();
      }
    };
    rec.onend = () => {
      state.recording = false;
      els.voiceBtn.classList.remove("recording");
      els.voiceBtn.innerHTML = "&#127908; Voice";
    };
    rec.onerror = () => {
      toast("Could not capture voice input.", "error");
      state.recording = false;
      els.voiceBtn.classList.remove("recording");
      els.voiceBtn.innerHTML = "&#127908; Voice";
    };
    rec.start();
  });

  els.chipSearchBtn.addEventListener("click", () => toggleActionMode("search"));
  els.chipNoteBtn.addEventListener("click", () => toggleActionMode("note"));
  els.chipImageBtn.addEventListener("click", () => toggleActionMode("image"));
  els.chipVideoBtn.addEventListener("click", () => toggleActionMode("video"));

  // Messages delegation (tool chips, copy code, lightbox)
  els.messagesList.addEventListener("click", async (e) => {
    const copyBtn = e.target.closest("[data-copy]");
    if (copyBtn) {
      const code = copyBtn.closest(".code-block")?.querySelector("code")?.textContent || "";
      await navigator.clipboard.writeText(code);
      copyBtn.textContent = "Copied!";
      setTimeout(() => (copyBtn.textContent = "Copy"), 1500);
      return;
    }
    const noteChip = e.target.closest("[data-open-note]");
    if (noteChip) {
      switchView("notes");
      await openNote(noteChip.dataset.openNote);
      return;
    }
    const imgChip = e.target.closest("[data-open-image]");
    if (imgChip) {
      openLightbox(imgChip.dataset.openImage, "");
      return;
    }
    const copyMsgBtn = e.target.closest("[data-copy-msg]");
    if (copyMsgBtn) {
      const m = state.messages[Number(copyMsgBtn.dataset.copyMsg)];
      if (m) {
        await navigator.clipboard.writeText(m.content);
        toast("Copied message");
      }
      return;
    }
    const speakBtn = e.target.closest("[data-speak-msg]");
    if (speakBtn) {
      const m = state.messages[Number(speakBtn.dataset.speakMsg)];
      if (m) {
        speakText(m.content, { autoListenAfter: false });
        toast("Reading aloud…");
      }
      return;
    }
    const regenBtn = e.target.closest("[data-regen]");
    if (regenBtn && state.activeConversationId && !state.sending) {
      state.sending = true;
      regenBtn.disabled = true;
      try {
        const res = await api(`/api/conversations/${encodeURIComponent(state.activeConversationId)}/regenerate`, {
          method: "POST",
        });
        state.messages[state.messages.length - 1] = res.assistant_message;
        renderMessages();
        await refreshCounts(res.assistant_message.tool_events || []);
      } catch (err) {
        toast(err.message, "error");
      } finally {
        state.sending = false;
      }
      return;
    }
    const img = e.target.closest("[data-lightbox-url]");
    if (img) {
      openLightbox(img.dataset.lightboxUrl, img.dataset.lightboxPrompt);
    }
  });

  // Notes
  let searchTimer;
  els.notesSearchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => loadNotes(els.notesSearchInput.value), 160);
  });
  els.newNoteBtn.addEventListener("click", newNoteDraft);
  els.saveNoteBtn.addEventListener("click", () => saveCurrentNote().catch((e) => toast(e.message, "error")));
  els.deleteNoteBtn.addEventListener("click", async () => {
    if (!state.activeNoteFilename) return;
    await api(`/api/notes/${encodeURIComponent(state.activeNoteFilename)}`, { method: "DELETE" });
    state.activeNoteFilename = null;
    els.notesForm.classList.add("hidden");
    els.notesEmpty.classList.remove("hidden");
    toast("Note deleted");
    await loadNotes(els.notesSearchInput.value);
  });
  els.askAboutNoteBtn.addEventListener("click", () => {
    if (!state.activeNoteFilename) return;
    const title = els.noteTitleInput.value.trim() || state.activeNoteFilename;
    switchView("chat");
    els.chatInput.value = `Read my note "${title}" and help me refine or expand it.`;
    els.chatInput.focus();
    autoResizeChatInput();
  });
  els.notesList.addEventListener("click", (e) => {
    const card = e.target.closest(".note-card");
    if (card) openNote(card.dataset.filename);
  });

  // Studio
  document.querySelectorAll(".mode-tab").forEach((btn) => {
    btn.addEventListener("click", () => switchStudioMode(btn.dataset.studioMode));
  });

  document.querySelectorAll(".ratio-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll(".ratio-pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      state.studioRatio = pill.dataset.ratio;
    });
  });

  els.studioRefBtn.addEventListener("click", () => els.studioRefInput.click());
  els.studioRefInput.addEventListener("change", async () => {
    const f = els.studioRefInput.files?.[0];
    if (!f) return;
    const fd = new FormData();
    fd.append("file", f);
    try {
      const res = await fetch("/api/uploads", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data?.detail || "Upload failed");
      state.studioRefFile = data;
      els.studioRefLabel.textContent = `Ref: ${data.original_name}`;
      els.studioRefClearBtn.classList.remove("hidden");
    } catch (err) {
      toast(err.message, "error");
    }
    els.studioRefInput.value = "";
  });
  els.studioRefClearBtn.addEventListener("click", () => {
    state.studioRefFile = null;
    els.studioRefLabel.textContent = "";
    els.studioRefClearBtn.classList.add("hidden");
  });

  els.studioForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const prompt = els.studioPrompt.value.trim();
    if (!prompt) return;
    const isVideo = state.studioMode === "video";
    els.studioGenBtn.disabled = true;
    els.studioGenBtn.textContent = isVideo ? "Submitting…" : "Generating…";
    try {
      if (isVideo) {
        await api("/api/videos/generate", {
          method: "POST",
          body: JSON.stringify({
            prompt,
            aspect_ratio: state.studioRatio,
            duration: parseInt(els.videoDuration.value, 10) || 5,
            resolution: els.videoResolution.value || "720p",
          }),
        });
        els.studioPrompt.value = "";
        toast("Video job submitted to Higgsfield — polling status…", "ok");
        await loadVideos();
      } else {
        await api("/api/images/generate", {
          method: "POST",
          body: JSON.stringify({
            prompt,
            aspect_ratio: state.studioRatio,
            reference_filename: state.studioRefFile?.filename || null,
          }),
        });
        els.studioPrompt.value = "";
        toast("Image generated & saved locally", "ok");
        await loadImages();
      }
    } catch (err) {
      toast(err.message, "error");
    } finally {
      els.studioGenBtn.disabled = false;
      els.studioGenBtn.textContent = isVideo ? "Generate video" : "Generate image";
    }
  });

  // Prompts Library
  els.promptForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const title = els.promptTitleInput.value.trim();
    const category = els.promptCategoryInput.value.trim() || "General";
    const prompt = els.promptBodyInput.value.trim();
    if (!title || !prompt) {
      toast("Title and prompt text are required.", "error");
      return;
    }
    await api("/api/prompts", {
      method: "POST",
      body: JSON.stringify({ title, category, prompt }),
    });
    els.promptTitleInput.value = "";
    els.promptCategoryInput.value = "";
    els.promptBodyInput.value = "";
    toast("Template saved", "ok");
    await loadPrompts();
  });

  els.promptGrid.addEventListener("click", async (e) => {
    const useBtn = e.target.closest("[data-use-prompt]");
    if (useBtn) {
      const tpl = state.prompts.find((p) => p.id === useBtn.dataset.usePrompt);
      if (tpl) {
        switchView("chat");
        els.chatInput.value = tpl.prompt;
        els.chatInput.focus();
        autoResizeChatInput();
      }
      return;
    }
    const delBtn = e.target.closest("[data-del-prompt]");
    if (delBtn) {
      await api(`/api/prompts/${delBtn.dataset.delPrompt}`, { method: "DELETE" });
      toast("Template deleted");
      await loadPrompts();
    }
  });

  els.videoGrid.addEventListener("click", async (e) => {
    const del = e.target.closest("[data-del-vid]");
    if (del) {
      await api(`/api/videos/${del.dataset.delVid}`, { method: "DELETE" });
      toast("Video deleted");
      await loadVideos();
    }
  });

  els.galleryGrid.addEventListener("click", async (e) => {
    const del = e.target.closest("[data-del-img]");
    if (del) {
      await api(`/api/images/${del.dataset.delImg}`, { method: "DELETE" });
      toast("Image deleted");
      await loadImages();
      return;
    }
    const img = e.target.closest("[data-lightbox-url]");
    if (img) openLightbox(img.dataset.lightboxUrl, img.dataset.lightboxPrompt);
  });

  els.closeLightboxBtn.addEventListener("click", () => els.lightboxDialog.close());
  els.lightboxDialog.addEventListener("click", (e) => {
    if (e.target === els.lightboxDialog) els.lightboxDialog.close();
  });

  // Ctrl+K jumps to note search
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      switchView("notes");
      els.notesSearchInput.focus();
    }
  });
}

/* Auth UI */
function setAuthMode(mode) {
  state.authMode = mode === "signup" ? "signup" : "login";
  document.querySelectorAll(".auth-tab").forEach((b) => {
    b.classList.toggle("active", b.dataset.authTab === state.authMode);
  });
  const isSignup = state.authMode === "signup";
  els.authNameField.classList.toggle("hidden", !isSignup);
  els.authPasswordInput.setAttribute("autocomplete", isSignup ? "new-password" : "current-password");
  els.authSubmitBtn.textContent = isSignup ? "Create account" : "Sign in";
  els.authError.classList.add("hidden");
}

function showAuthScreen(show) {
  els.authScreen.classList.toggle("hidden", !show);
  els.appShell.classList.toggle("hidden", show);
  if (show) {
    setTimeout(() => els.authEmailInput.focus(), 50);
  }
}

function renderAccountStrip() {
  if (!state.user) {
    els.accountStrip.classList.add("hidden");
    return;
  }
  els.accountStrip.classList.remove("hidden");
  if (state.user.is_guest) {
    els.accountName.textContent = "Guest Mode";
    els.accountEmail.textContent = "Email optional · private on this device";
    els.logoutBtn.textContent = "Sign in";
  } else {
    els.accountName.textContent = state.user.display_name || state.user.email;
    els.accountEmail.textContent = state.user.email;
    els.logoutBtn.textContent = "Sign out";
  }
}

async function bootAuthenticatedWorkspace() {
  showAuthScreen(false);
  renderAccountStrip();
  await Promise.all([loadSettings(), loadVoices(), loadConversations(), refreshCounts()]);
}

function bindAuthEvents() {
  els.guestContinueBtn.addEventListener("click", async () => {
    els.authError.classList.add("hidden");
    els.guestContinueBtn.disabled = true;
    els.guestContinueBtn.textContent = "Starting guest session…";
    try {
      const data = await api("/api/auth/guest", { method: "POST" });
      state.user = data.user;
      await bootAuthenticatedWorkspace();
      toast("Welcome! Continuing as Guest.", "ok");
    } catch (err) {
      els.authError.textContent = err.message;
      els.authError.classList.remove("hidden");
    } finally {
      els.guestContinueBtn.disabled = false;
      els.guestContinueBtn.textContent = "Continue as Guest";
    }
  });

  document.querySelectorAll(".auth-tab").forEach((btn) => {
    btn.addEventListener("click", () => setAuthMode(btn.dataset.authTab));
  });

  els.authForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    els.authError.classList.add("hidden");
    els.authSubmitBtn.disabled = true;
    const isSignup = state.authMode === "signup";
    const endpoint = isSignup ? "/api/auth/signup" : "/api/auth/login";
    const payload = {
      email: els.authEmailInput.value.trim(),
      password: els.authPasswordInput.value,
    };
    if (isSignup) payload.display_name = els.authNameInput.value.trim();

    try {
      const data = await api(endpoint, { method: "POST", body: JSON.stringify(payload) });
      state.user = data.user;
      els.authPasswordInput.value = "";
      await bootAuthenticatedWorkspace();
      toast(isSignup ? "Account created! Welcome to MoodyAI." : "Signed in!", "ok");
    } catch (err) {
      els.authError.textContent = err.message;
      els.authError.classList.remove("hidden");
    } finally {
      els.authSubmitBtn.disabled = false;
    }
  });

  els.logoutBtn.addEventListener("click", async () => {
    try {
      await api("/api/auth/logout", { method: "POST" });
    } catch {}
    state.user = null;
    state.conversations = [];
    state.messages = [];
    state.activeConversationId = null;
    renderAccountStrip();
    renderConversationList();
    renderMessages();
    showAuthScreen(true);
    toast("Signed out");
  });
}

async function init() {
  applySurfaceTone(localStorage.getItem("moodyai_surface") || "warm");
  applyTheme(localStorage.getItem("moodyai_theme") || "dark");
  const savedBg = localStorage.getItem("moodyai_custom_bg");
  if (savedBg) applyCustomBg(savedBg);
  bindAuthEvents();
  bindEvents();
  try {
    const me = await api("/api/auth/me");
    if (me.user) {
      state.user = me.user;
      await bootAuthenticatedWorkspace();
    } else {
      setAuthMode(me.has_users ? "login" : "signup");
      els.authHint.textContent = me.has_users
        ? "Email is optional—tap Continue as Guest above anytime."
        : "Tap Continue as Guest to start instantly, or create an optional owner account.";
      showAuthScreen(true);
    }
  } catch (err) {
    toast(`Could not load MoodyAI backend: ${err.message}`, "error");
  }
}

init();
