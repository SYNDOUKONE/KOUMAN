/**
 * KOUMAN AI — Frontend Logic & Audio Pipeline (v0.5.0)
 * - Système de profils locaux (login screen)
 * - Gestion de sessions multiples (sidebar)
 * - Lecteur audio interactif avec contrôle de vitesse
 * - Validation bidirectionnelle FR⟷DYU (K3/K6)
 */

// --- SCÉNARIOS DE VALIDATION BIDIRECTIONNELS ---
const SCENARIOS_BIDI = [
  { id: "FR_01", direction: "fr->dyu", src_lang: "fr", tgt_lang: "dyu", cat: "Salutation", text: "Bonjour comment allez-vous ?", ref: "Aw ni sɔgɔma aw ka kɛnɛ wa ?" },
  { id: "FR_02", direction: "fr->dyu", src_lang: "fr", tgt_lang: "dyu", cat: "Commerce", text: "Je vais au marché pour acheter du riz.", ref: "N bɛ taa sugu la ka malo san." },
  { id: "FR_03", direction: "fr->dyu", src_lang: "fr", tgt_lang: "dyu", cat: "Santé", text: "Où se trouve le centre de santé ?", ref: "Dɔgɔtɔrɔso bɛ min ?" },
  { id: "FR_04", direction: "fr->dyu", src_lang: "fr", tgt_lang: "dyu", cat: "Commerce", text: "Ce prix est très cher diminue un peu s'il te plaît.", ref: "Sɔngɔ nin ka gɛlɛn kosɛbɛ dɔ dɔgɔya dusu la." },
  { id: "FR_05", direction: "fr->dyu", src_lang: "fr", tgt_lang: "dyu", cat: "Quotidien", text: "Donne-moi un peu d'eau s'il te plaît.", ref: "Jii dɔɔnin di n ma dusu la." },
  { id: "FR_06", direction: "fr->dyu", src_lang: "fr", tgt_lang: "dyu", cat: "Travail", text: "Le travail est difficile mais il est très utile.", ref: "Baara ka gɛlɛn nka a nafa ka bon kosɛbɛ." },
  { id: "FR_07", direction: "fr->dyu", src_lang: "fr", tgt_lang: "dyu", cat: "Présentation", text: "Comment vous appelez-vous ?", ref: "Aw tɔgɔ bi di ?" },
  { id: "FR_08", direction: "fr->dyu", src_lang: "fr", tgt_lang: "dyu", cat: "Météo", text: "Est-ce qu'il va pleuvoir aujourd'hui ?", ref: "Sanji bɛna na bi wa ?" },
  { id: "FR_09", direction: "fr->dyu", src_lang: "fr", tgt_lang: "dyu", cat: "Langue", text: "Je comprends la langue dioula un peu.", ref: "Ne bɛ dioula kan mɛn dɔɔnin." },
  { id: "FR_10", direction: "fr->dyu", src_lang: "fr", tgt_lang: "dyu", cat: "Remerciement", text: "Merci beaucoup pour votre aide précieuse.", ref: "I ni cɛ kosɛbɛ aw ka dɛmɛ la." },
  { id: "DYU_01", direction: "dyu->fr", src_lang: "dyu", tgt_lang: "fr", cat: "Salutation", text: "Aw ni sɔgɔma, i ka kɛnɛ wa ?", ref: "Bonjour, comment vas-tu ?" },
  { id: "DYU_02", direction: "dyu->fr", src_lang: "dyu", tgt_lang: "fr", cat: "Commerce", text: "N bɛ taa sugu la bi ka malo san.", ref: "Je vais au marché aujourd'hui pour acheter du riz." },
  { id: "DYU_03", direction: "dyu->fr", src_lang: "dyu", tgt_lang: "fr", cat: "Santé", text: "Dɔgɔtɔrɔso bɛ min ?", ref: "Où se trouve le centre de santé ?" },
  { id: "DYU_04", direction: "dyu->fr", src_lang: "dyu", tgt_lang: "fr", cat: "Commerce", text: "Sɔngɔ ka gɛlɛn kosɛbɛ, dɔ dɔgɔya.", ref: "Le prix est trop cher, diminue un peu." },
  { id: "DYU_05", direction: "dyu->fr", src_lang: "dyu", tgt_lang: "fr", cat: "Quotidien", text: "Jii di n ma dusu la.", ref: "Donne-moi de l'eau s'il te plaît." },
  { id: "DYU_06", direction: "dyu->fr", src_lang: "dyu", tgt_lang: "fr", cat: "Famille", text: "Denmisɛn bɛ sunɔgɔ bon kɔnɔ.", ref: "L'enfant dort dans la chambre." },
  { id: "DYU_07", direction: "dyu->fr", src_lang: "dyu", tgt_lang: "fr", cat: "Présentation", text: "I tɔgɔ bi di ?", ref: "Comment t'appelles-tu ?" },
  { id: "DYU_08", direction: "dyu->fr", src_lang: "dyu", tgt_lang: "fr", cat: "Météo", text: "Sanji bɛ na bi wa ?", ref: "Va-t-il pleuvoir aujourd'hui ?" },
  { id: "DYU_09", direction: "dyu->fr", src_lang: "dyu", tgt_lang: "fr", cat: "Entraide", text: "I bɛ se ka n dɛmɛ wa ?", ref: "Peux-tu m'aider ?" },
  { id: "DYU_10", direction: "dyu->fr", src_lang: "dyu", tgt_lang: "fr", cat: "Remerciement", text: "An bɛ bɛn sini, i ni cɛ kosɛbɛ.", ref: "À demain, merci beaucoup." },
];

// --- SUGGESTIONS ÉPURÉES POUR NOUVELLE CONVERSATION ---
const SUGGESTIONS_PROMPTS = {
  fr: [
    { icon: "🌾", cat: "Commerce & Marché", text: "Combien coûte le sac de riz au marché aujourd'hui ?" },
    { icon: "🏥", cat: "Santé & Soins", text: "Où se trouve le centre de santé le plus proche ?" },
    { icon: "🌦️", cat: "Météo du jour", text: "Est-ce qu'il va pleuvoir aujourd'hui ?" },
    { icon: "🤝", cat: "Salutations", text: "Comment saluer les aînés avec respect en dioula ?" },
    { icon: "🚗", cat: "Transport", text: "Je cherche un taxi pour aller au grand marché." },
    { icon: "💡", cat: "Culture mandingue", text: "Explique-moi le proverbe : 'Dɔɔni-dɔɔni kɔnɔ bɛ nyɛa da'." },
    { icon: "🍲", cat: "Gastronomie", text: "Quels sont les ingrédients pour préparer un bon tô avec sauce gombo ?" },
    { icon: "📚", cat: "Langue & Politesse", text: "Comment dit-on 'merci pour votre hospitalité' en dioula ?" },
  ],
  dyu: [
    { icon: "🌾", cat: "Sugu la", text: "N bɛ taa sugu la bi ka malo san." },
    { icon: "🏥", cat: "Kɛnɛya", text: "Dɔgɔtɔrɔso bɛ min yɔrɔ juman ?" },
    { icon: "🌧️", cat: "Sanji", text: "Sanji bɛna na bi wa ?" },
    { icon: "🤝", cat: "Foli ni sabali", text: "Aw ni sɔgɔma, i ka kɛnɛ wa ?" },
    { icon: "🏠", cat: "So kɔnɔ", text: "Jii dɔɔnin di n ma dusu la." },
    { icon: "💼", cat: "Baara la", text: "Baara ka gɛlɛn nka a nafa ka bon kosɛbɛ." },
    { icon: "👨‍👩‍👧", cat: "Somɔgɔw", text: "Somɔgɔw bɛ di ? Denmisɛnw bɛ kɛnɛya la wa ?" },
    { icon: "🌙", cat: "Sini foli", text: "An bɛ bɛn sini, Ala k'an si hɛrɛ la." },
  ]
};

let activeFilter = "all";

// ==========================================================================
// GESTION DES PROFILS & SESSIONS (localStorage)
// ==========================================================================
const STORAGE_KEY = "kouman_profiles";

function loadProfiles() {
  try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}"); } catch { return {}; }
}

function saveProfiles(profiles) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(profiles));
}

function createProfile(name) {
  const profiles = loadProfiles();
  const id = "profile_" + Date.now();
  profiles[id] = { id, name, createdAt: Date.now(), sessions: [] };
  saveProfiles(profiles);
  return profiles[id];
}

function getProfile(id) {
  return loadProfiles()[id] || null;
}

function createSession(profileId, title = "Nouvelle conversation", mode = "fr->dyu") {
  const profiles = loadProfiles();
  const profile = profiles[profileId];
  if (!profile) return null;
  const sessionId = "sess_" + Date.now() + "_" + Math.random().toString(36).slice(2, 7);
  const now = Date.now();
  const session = { id: sessionId, title, mode, createdAt: now, updatedAt: now, messageCount: 0, messages: [] };
  if (!profile.sessions) profile.sessions = [];
  profile.sessions.unshift(session);
  saveProfiles(profiles);
  return session;
}

function updateSessionTitle(profileId, sessionId, title) {
  const profiles = loadProfiles();
  const profile = profiles[profileId];
  if (!profile) return;
  const session = (profile.sessions || []).find(s => s.id === sessionId);
  if (session) {
    session.title = title;
    session.updatedAt = Date.now();
    if (session.messages) session.messageCount = session.messages.length;
  }
  saveProfiles(profiles);
}

function setSessionMode(profileId, sessionId, mode) {
  const profiles = loadProfiles();
  const profile = profiles[profileId];
  if (!profile) return;
  const session = (profile.sessions || []).find(s => s.id === sessionId);
  if (session) {
    session.mode = mode;
    session.updatedAt = Date.now();
  }
  saveProfiles(profiles);
}

function addMessageToSession(profileId, sessionId, message) {
  const profiles = loadProfiles();
  const profile = profiles[profileId];
  if (!profile) return;
  const session = (profile.sessions || []).find(s => s.id === sessionId);
  if (!session) return;
  if (!session.messages) session.messages = [];
  session.messages.push(message);
  session.updatedAt = Date.now();
  // Limite de sécurité pour éviter de saturer le localStorage
  if (session.messages.length > 100) {
    session.messages = session.messages.slice(-100);
  }
  session.messageCount = session.messages.length;
  saveProfiles(profiles);
}

function deleteSession(profileId, sessionId) {
  const profiles = loadProfiles();
  const profile = profiles[profileId];
  if (!profile) return;
  profile.sessions = (profile.sessions || []).filter(s => s.id !== sessionId);
  saveProfiles(profiles);
}

// ==========================================================================
// ÉCRAN DE LOGIN
// ==========================================================================
function cacheAuthenticatedUser(user) {
  const profiles = loadProfiles();
  const profile = profiles[user.id] || { id: user.id, sessions: [], createdAt: Date.now() };
  profile.name = user.name;
  profile.email = user.email || "";
  profile.picture = user.picture || "";
  profile.authProvider = user.auth_provider;
  profile.tokenBalance = user.token_balance;
  profile.lastActive = Date.now();
  profiles[user.id] = profile;
  saveProfiles(profiles);
  localStorage.setItem("kouma_active_profile", user.id);
  return user.id;
}

function authProviderLabel(provider) {
  if (provider === "google") return "Google";
  if (provider === "email") return "E-mail";
  return "Compte";
}

class LoginScreen {
  constructor(onLogin) {
    this.onLogin = onLogin;
    this.el = document.getElementById("login-screen");
    this.googleContainer = document.getElementById("google-signin-container");
    this.googleBox = document.getElementById("google-auth-box");
    this.googleOriginHint = document.getElementById("google-origin-hint");
    this.form = document.getElementById("email-auth-form");
    this.emailInput = document.getElementById("input-auth-email");
    this.passwordInput = document.getElementById("input-auth-password");
    this.submitButton = document.getElementById("btn-email-auth");
    this.modeButton = document.getElementById("btn-toggle-auth-mode");
    this.title = document.getElementById("auth-title");
    this.errorBox = document.getElementById("auth-error");
    this.mode = "login";
    this.apiUrl = "";
    this.el.style.visibility = "visible";
    if (this.googleContainer) this.googleContainer.innerHTML = "";
    this.bindEvents();
    this.setMode("login");
    this.initGoogleAuth();
  }

  setMode(mode) {
    this.mode = mode;
    const isRegister = mode === "register";
    this.title.textContent = isRegister ? "Créer un compte" : "Connexion";
    this.submitButton.textContent = isRegister ? "Créer mon compte" : "Se connecter";
    this.modeButton.textContent = isRegister
      ? "Déjà un compte ? Se connecter"
      : "Créer un compte";
    this.passwordInput.autocomplete = isRegister ? "new-password" : "current-password";
    this.errorBox.classList.add("hidden");
    this.errorBox.textContent = "";
  }

  showError(message) {
    this.errorBox.textContent = message;
    this.errorBox.classList.remove("hidden");
  }

  setBusy(busy) {
    this.submitButton.disabled = busy;
    this.submitButton.textContent = busy
      ? "Veuillez patienter..."
      : (this.mode === "register" ? "Créer mon compte" : "Se connecter");
  }

  async initGoogleAuth() {
    const hostname = window.location.hostname;
    const isRawIp = /^\d{1,3}(?:\.\d{1,3}){3}$/.test(hostname);
    if (isRawIp && hostname !== "127.0.0.1") {
      this.googleBox?.classList.add("hidden");
      this.googleOriginHint?.classList.remove("hidden");
      return;
    }
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/auth/config`);
      if (!res.ok) return;
      const cfg = await res.json();
      if (!cfg.google_enabled || !cfg.google_client_id) {
        this.googleBox?.classList.add("hidden");
        return;
      }
      const tryRender = (attempts = 0) => {
        if (window.google?.accounts?.id && this.googleContainer) {
          window.google.accounts.id.initialize({
            client_id: cfg.google_client_id,
            callback: (resp) => this.handleGoogleCredential(resp),
          });
          window.google.accounts.id.renderButton(this.googleContainer, {
            theme: "outline",
            size: "large",
            width: 320,
            text: "continue_with",
            locale: "fr",
          });
        } else if (attempts < 15) {
          setTimeout(() => tryRender(attempts + 1), 250);
        }
      };
      tryRender();
    } catch { }
  }

  async handleGoogleCredential(response) {
    if (!response?.credential) return;
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/auth/google`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ credential: response.credential }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error?.message || "Échec de la connexion Google.");
      this.finishLogin(data);
    } catch (err) {
      this.showError(err.message || "La connexion Google a échoué.");
    }
  }

  bindEvents() {
    this.form.addEventListener("submit", (event) => this.submitEmail(event));
    this.modeButton.addEventListener("click", () => {
      this.setMode(this.mode === "login" ? "register" : "login");
    });
  }

  async submitEmail(event) {
    event.preventDefault();
    const email = this.emailInput.value.trim().toLowerCase();
    const password = this.passwordInput.value;
    if (!email || !this.emailInput.checkValidity()) {
      this.showError("Saisissez une adresse e-mail valide.");
      return;
    }
    if (password.length < 8 || password.length > 128) {
      this.showError("Le mot de passe doit contenir entre 8 et 128 caractères.");
      return;
    }

    this.setBusy(true);
    this.errorBox.classList.add("hidden");
    try {
      const endpoint = this.mode === "register" ? "register" : "login";
      const res = await fetch(`${this.apiUrl}/api/v1/auth/${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error?.message || "Connexion impossible.");
      this.finishLogin(data);
    } catch (err) {
      this.showError(err.message || "Connexion impossible. Vérifiez votre réseau et réessayez.");
    } finally {
      this.setBusy(false);
    }
  }

  finishLogin(data) {
    localStorage.setItem("kouma_jwt", data.access_token);
    const profileId = cacheAuthenticatedUser(data.user);

    this.el.style.animation = "loginCardOut 0.3s ease forwards";
    setTimeout(() => {
      this.el.style.display = "none";
      this.onLogin(profileId);
    }, 300);
  }
}

// ==========================================================================
// APPLICATION PRINCIPALE
// ==========================================================================
class KoumanApp {
  constructor(profileId) {
    // Nettoyer l'instance précédente si elle existe (retour depuis logout)
    if (window.koumanApp && window.koumanApp !== this) {
      window.koumanApp.destroy();
    }

    this.profileId = profileId;
    this.profile = getProfile(profileId);
    this.apiUrl = "";
    this.apiKey = localStorage.getItem("kouma_api_key") || "";
    this.jwtToken = localStorage.getItem("kouma_jwt") || "";
    this.currentSessionId = null;
    this.currentSession = null;
    this.pendingDeleteSessionId = null;
    this._sessionSyncQueues = new Map();

    this.mediaRecorder = null;
    this.audioChunks = [];
    this.isRecording = false;
    this.isStartingRecording = false;
    this.isStoppingRecording = false;
    this.isProcessingVoice = false;  // Guard anti-double-envoi
    this.activeAudio = null;
    this.isRecordingTranslate = false;
    this.translateMediaRecorder = null;
    this.translateAudioChunks = [];
    this.voiceLang = "dyu";  // Langue de la voix par défaut : Dioula ("dyu")
    this.currentMode = "fr->dyu";  // Mode par défaut : Français ➔ Dioula

    this.initDOMElements();
    this.bindEvents();

    // Charger ou créer une session par défaut
    const sessions = this.profile.sessions || [];
    if (sessions.length > 0) {
      this.loadSession(sessions[0].id);
    } else {
      this.newConversation();
    }

    this.renderScenarios();
    this.renderSidebar();
    this.checkHealth();
    this.updateTokenBadge(this.profile?.tokenBalance ?? 50000);
    this.syncSessionsFromServer();
    this.refreshAccountStats();
  }

  initDOMElements() {
    // Onglets
    this.tabChat = document.getElementById("tab-btn-chat");
    this.tabTranslate = document.getElementById("tab-btn-translate");
    this.paneChat = document.getElementById("pane-chat");
    this.paneTranslate = document.getElementById("pane-translate");

    // Chat
    this.messagesContainer = document.getElementById("messages-container");
    this.welcomeHero = document.getElementById("welcome-hero");
    this.chatInput = document.getElementById("chat-input-text");
    this.btnSend = document.getElementById("btn-send-message");
    this.btnCancelRequest = document.getElementById("btn-cancel-request");
    this.btnRecord = document.getElementById("btn-record-voice");
    this.micIcon = document.getElementById("mic-icon");
    this.btnVoiceLang = document.getElementById("btn-voice-lang");
    this.selectRate = document.getElementById("select-speaking-rate");
    this.scenariosQuickBar = document.getElementById("scenarios-quick-bar");
    this.welcomeChipsContainer = document.getElementById("welcome-chips-container");
    this.welcomeUsername = document.getElementById("welcome-username");
    this.headerConvName = document.getElementById("header-conv-name");

    // Mode de conversation
    this.btnChatModeSelector = document.getElementById("btn-chat-mode-selector");
    this.chatModeDropdown = document.getElementById("chat-mode-dropdown");
    this.chatModeIcon = document.getElementById("chat-mode-icon");
    this.chatModeLabel = document.getElementById("chat-mode-label");

    // Sidebar
    this.sidebar = document.getElementById("sessions-sidebar");
    this.sidebarOverlay = document.getElementById("sidebar-overlay");
    this.sessionsList = document.getElementById("sessions-list");
    this.sidebarProfileName = document.getElementById("sidebar-profile-name");
    this.sidebarProfileMeta = document.getElementById("sidebar-profile-meta");
    this.sidebarAvatar = document.getElementById("sidebar-avatar");
    this.btnNewConv = document.getElementById("btn-new-conversation");
    this.btnOpenSidebar = document.getElementById("btn-open-sidebar");
    this.btnCloseSidebar = document.getElementById("btn-close-sidebar");
    this.btnLogout = document.getElementById("btn-logout");

    // Inspector
    this.inspector = document.getElementById("pipeline-inspector");
    this.inspectorOverlay = document.getElementById("inspector-overlay");
    this.btnCloseInspector = document.getElementById("btn-close-inspector");
    this.btnToggleInspector = document.getElementById("btn-toggle-inspector");
    this.statTotalMs = document.getElementById("stat-total-ms");
    this.statSttMs = document.getElementById("stat-stt-ms");
    this.stepSttText = document.getElementById("step-stt-text");
    this.stepSttModel = document.getElementById("step-stt-model");
    this.statMtInMs = document.getElementById("stat-mt-in-ms");
    this.stepMtInText = document.getElementById("step-mt-in-text");
    this.stepMtInModel = document.getElementById("step-mt-in-model");
    this.statLlmMs = document.getElementById("stat-llm-ms");
    this.stepLlmText = document.getElementById("step-llm-text");
    this.statLlmName = document.getElementById("stat-llm-name");
    this.statMtOutMs = document.getElementById("stat-mt-out-ms");
    this.stepMtOutText = document.getElementById("step-mt-out-text");
    this.stepMtOutModel = document.getElementById("step-mt-out-model");
    this.statTtsMs = document.getElementById("stat-tts-ms");
    this.stepTtsText = document.getElementById("step-tts-text");
    this.stepTtsModel = document.getElementById("step-tts-model");
    this.inspectorStatusBadge = document.getElementById("inspector-status-badge");

    // Statut & Modal
    this.statusBadge = document.getElementById("server-status-badge");
    this.statusText = document.getElementById("server-status-text");
    this.modalSettings = document.getElementById("modal-settings");
    this.btnOpenSettings = document.getElementById("btn-open-settings");
    this.btnCloseSettings = document.getElementById("btn-close-settings");

    // Modal suppression
    this.modalDeleteConv = document.getElementById("modal-delete-conv");
    this.btnCancelDelete = document.getElementById("btn-cancel-delete");
    this.btnCancelDelete2 = document.getElementById("btn-cancel-delete-2");
    this.btnConfirmDelete = document.getElementById("btn-confirm-delete");

    // Traducteur Direct
    this.selectSrcLang = document.getElementById("select-src-lang");
    this.selectTgtLang = document.getElementById("select-tgt-lang");
    this.translateSrcText = document.getElementById("translate-src-text");
    this.translateTgtText = document.getElementById("translate-tgt-text");
    this.btnRunTranslate = document.getElementById("btn-run-translate");
    this.btnSwapLanguages = document.getElementById("btn-swap-languages");
    this.btnClearSrc = document.getElementById("btn-clear-src");
    this.btnCopyTgt = document.getElementById("btn-copy-tgt");
    this.btnListenDirect = document.getElementById("btn-listen-direct-tts");
    this.btnDirectTtsSpeed = document.getElementById("btn-direct-tts-speed");
    this.translateTimeIndicator = document.getElementById("translate-time-indicator");
    this.btnRecordTranslateVoice = document.getElementById("btn-record-translate-voice");
    this.translateMicIcon = document.getElementById("translate-mic-icon");
    this.translateMicLabel = document.getElementById("translate-mic-label");
    this.translateMicStatus = document.getElementById("translate-mic-status");

    // Mode Live Mains-libres
    this.btnToggleLive = document.getElementById("btn-toggle-live");
    this.modalLiveMode = document.getElementById("modal-live-mode");
    this.btnCloseLiveMode = document.getElementById("btn-close-live-mode");
    this.btnLiveLangToggle = document.getElementById("btn-live-lang-toggle");
    this.liveLangBadgeSrc = document.getElementById("live-lang-badge-src");
    this.liveLangBadgeTgt = document.getElementById("live-lang-badge-tgt");
    this.liveOrb = document.getElementById("live-orb");
    this.liveStatusPill = document.getElementById("live-status-pill");
    this.liveStatusText = document.getElementById("live-status-text");
    this.liveHintText = document.getElementById("live-hint-text");
    this.btnLivePause = document.getElementById("btn-live-pause");
    this.btnLivePauseLabel = document.getElementById("btn-live-pause-label");
    this.btnLiveSendNow = document.getElementById("btn-live-send-now");
    this.btnLiveExit = document.getElementById("btn-live-exit");
    this.isLiveMode = false;
    this.isLivePaused = false;
    this.liveStream = null;
    this.liveAudioCtx = null;
    this.liveAudioSource = null;
    this.liveAnalyser = null;
    this.liveMediaRecorder = null;
    this.liveAudioChunks = [];
    this.liveVadInterval = null;
    this.liveVadData = null;
    this.liveVadTimeData = null;
    this.liveHasSpoken = false;
    this.liveSpeechCandidateStart = 0;
    this.liveSilenceStartTime = 0;
    this.liveSpeechStartTime = 0;
    this.liveNoiseFloor = 2;
    this.liveListeningStarting = false;
    this.liveCurrentAudio = null;

    // Welcome username
    if (this.welcomeUsername) {
      this.welcomeUsername.textContent = `${this.profile.name} !`;
    }

    // Sidebar profile info
    if (this.sidebarProfileName) {
      this.sidebarProfileName.textContent = this.profile.name;
    }
    if (this.sidebarAvatar) {
      this.sidebarAvatar.textContent = this.profile.name.charAt(0).toUpperCase();
    }
  }

  bindEvents() {
    // Navigation tabs
    this.tabChat.addEventListener("click", () => this.switchTab("chat"));
    this.tabTranslate.addEventListener("click", () => this.switchTab("translate"));

    // Chat actions (assignation directe .onclick pour empêcher tout listener dupliqué)
    this.btnSend.onclick = (e) => { e.preventDefault(); this.sendTextMessage(); };
    this.chatInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); this.sendTextMessage(); }
    });
    this.btnRecord.onclick = (e) => { e.preventDefault(); this.toggleVoiceRecording(); };
    if (this.btnCancelRequest) this.btnCancelRequest.onclick = () => this._cancelRequest();

    // Toggle langue voix
    this.btnVoiceLang?.addEventListener("click", () => {
      this.voiceLang = this.voiceLang === "dyu" ? "fr" : "dyu";
      const isDyu = this.voiceLang === "dyu";
      if (this.btnVoiceLang) {
        this.btnVoiceLang.textContent = isDyu ? "🗣️" : "🇫🇷";
        this.btnVoiceLang.title = isDyu ? "Voix en Dioula (cliquer pour passer en Français)" : "Voix en Français (cliquer pour passer en Dioula)";
      }
      this.showToast(isDyu ? "🎙️ Voix : Dioula" : "🎙️ Voix : Français");
    });

    // Sélecteur de mode de conversation dans le Header
    this.btnChatModeSelector?.addEventListener("click", (e) => {
      e.stopPropagation();
      this.chatModeDropdown?.classList.toggle("open");
    });

    document.addEventListener("click", (e) => {
      if (!e.target.closest(".chat-mode-selector-wrapper")) {
        this.chatModeDropdown?.classList.remove("open");
      }
    });

    this.chatModeDropdown?.querySelectorAll(".mode-dropdown-item").forEach((item) => {
      item.addEventListener("click", () => {
        const mode = item.dataset.mode;
        if (mode) {
          this.setConversationMode(mode, true);
          this.chatModeDropdown?.classList.remove("open");
        }
      });
    });

    this.bindWelcomeModes();

    // Sidebar
    this.btnOpenSidebar?.addEventListener("click", () => this.openSidebar());
    this.btnCloseSidebar?.addEventListener("click", () => this.closeSidebar());
    this.sidebarOverlay?.addEventListener("click", () => this.closeSidebar());
    this.btnNewConv?.addEventListener("click", () => { this.newConversation(); this.closeSidebar(); });
    this.btnLogout?.addEventListener("click", () => this.logout());

    // Inspector toggle
    const toggleInspector = () => {
      const isOpen = this.inspector.classList.contains("open");
      this.inspector.classList.toggle("open", !isOpen);
      if (this.inspectorOverlay) this.inspectorOverlay.classList.toggle("open", !isOpen);
    };
    this.btnToggleInspector?.addEventListener("click", toggleInspector);
    this.btnCloseInspector?.addEventListener("click", () => {
      this.inspector.classList.remove("open");
      if (this.inspectorOverlay) this.inspectorOverlay.classList.remove("open");
    });
    if (this.inspectorOverlay) {
      this.inspectorOverlay.addEventListener("click", () => {
        this.inspector.classList.remove("open");
        this.inspectorOverlay.classList.remove("open");
      });
    }

    // Mode Live Mains-libres
    this.btnToggleLive?.addEventListener("click", () => this.openLiveMode());
    this.btnCloseLiveMode?.addEventListener("click", () => this.closeLiveMode());
    this.btnLiveExit?.addEventListener("click", () => this.closeLiveMode());
    this.btnLiveLangToggle?.addEventListener("click", () => this.toggleLiveLang());
    this.btnLivePause?.addEventListener("click", () => this.toggleLivePause());
    this.btnLiveSendNow?.addEventListener("click", () => this.handleLiveOrbAction());
    document.getElementById("live-orb")?.addEventListener("click", () => this.handleLiveOrbAction());
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && this.isLiveMode) this.closeLiveMode();
    });

    // Bouton rotation des suggestions de questions
    document.getElementById("btn-refresh-suggestions")?.addEventListener("click", () => this.rotateSuggestions());

    // Settings modal & Comptes/Tokens
    this.btnTokenPill = document.getElementById("btn-token-pill");
    this.headerTokenBalance = document.getElementById("header-token-balance");
    this.btnTokenPill?.addEventListener("click", () => {
      this.modalSettings.classList.add("open");
      this.refreshAccountStats();
    });
    this.btnOpenSettings?.addEventListener("click", () => {
      this.modalSettings.classList.add("open");
      this.refreshAccountStats();
    });
    this.btnCloseSettings?.addEventListener("click", () => this.modalSettings.classList.remove("open"));
    document.getElementById("btn-link-account")?.addEventListener("click", () => this.linkProviderAccount());

    // Insertion & Génération d'images dans le chat
    this.pendingImageFile = null;
    this.pendingImageDataUrl = null;
    this.isImageGenMode = false;
    this.chatImageInput = document.getElementById("chat-image-input");
    this.btnAttachImage = document.getElementById("btn-attach-image");
    this.btnGenerateImage = document.getElementById("btn-generate-image");
    this.btnClearImage = document.getElementById("btn-clear-image");

    this.btnAttachImage?.addEventListener("click", () => this.chatImageInput?.click());
    this.chatImageInput?.addEventListener("change", (e) => {
      const f = e.target.files?.[0];
      if (f) this.attachImageFile(f);
    });
    this.btnClearImage?.addEventListener("click", () => this.clearAttachedImage());
    this.btnGenerateImage?.addEventListener("click", () => {
      const val = this.chatInput?.value.trim();
      if (val) {
        this.generateImageFromPrompt(val);
      } else {
        this.isImageGenMode = !this.isImageGenMode;
        this.btnGenerateImage?.classList.toggle("active-img-mode", this.isImageGenMode);
        if (this.chatInput) {
          this.chatInput.placeholder = this.isImageGenMode
            ? "🎨 Décrivez l'image à générer (Dioula ou Français)..."
            : "Dioula ou Français...";
          this.chatInput.focus();
        }
      }
    });
    this.chatInput?.addEventListener("paste", (e) => {
      const items = e.clipboardData?.items || [];
      for (const item of items) {
        if (item.type && item.type.startsWith("image/")) {
          const f = item.getAsFile();
          if (f) {
            this.attachImageFile(f);
            e.preventDefault();
            break;
          }
        }
      }
    });

    // Mode Agence Orange
    this.agencyMode = "dyu->fr";
    this.agencySessionId = `agence_${Date.now()}`;
    this.isRecordingAgency = false;
    document.getElementById("btn-agency-dir-toggle")?.addEventListener("click", () => this.toggleAgencyDir());
    document.getElementById("btn-agency-send")?.addEventListener("click", () => this.sendAgencyText());
    document.getElementById("agency-input-text")?.addEventListener("keydown", (e) => {
      if (e.key === "Enter") this.sendAgencyText();
    });
    document.getElementById("btn-agency-record")?.addEventListener("click", () => this.toggleAgencyRecord());
    document.getElementById("btn-agency-ticket")?.addEventListener("click", () => this.createAgencyTicket());

    // Delete conv modal
    this.btnCancelDelete?.addEventListener("click", () => this.modalDeleteConv.classList.remove("open"));
    this.btnCancelDelete2?.addEventListener("click", () => this.modalDeleteConv.classList.remove("open"));
    this.btnConfirmDelete?.addEventListener("click", () => this.confirmDeleteSession());

    // Direct Translate
    this.btnRecordTranslateVoice?.addEventListener("click", () => this.toggleTranslateVoiceRecording());
    this.btnRunTranslate?.addEventListener("click", () => this.runDirectTranslate(false));
    this.btnSwapLanguages?.addEventListener("click", () => this.swapLanguages());
    this.btnClearSrc?.addEventListener("click", () => {
      this.translateSrcText.value = "";
      if (this.translateTgtText) {
        if ('value' in this.translateTgtText) this.translateTgtText.value = "";
        this.translateTgtText.textContent = "";
      }
      if (this.translateTimeIndicator) this.translateTimeIndicator.textContent = "";
      this.translateSrcText.focus();
    });
    this.translateSrcText?.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        this.runDirectTranslate();
      }
    });
    this.btnCopyTgt?.addEventListener("click", () => {
      const val = (this.translateTgtText?.value || this.translateTgtText?.textContent || "").trim();
      if (val) {
        navigator.clipboard.writeText(val);
        this.showToast("Traduction copiée !");
      }
    });

    // Direct TTS speed
    let directSpeed = 1.0;
    const directSpeeds = [0.75, 0.9, 1.0, 1.25, 1.5];
    if (this.btnDirectTtsSpeed) {
      this.btnDirectTtsSpeed.addEventListener("click", () => {
        const idx = directSpeeds.indexOf(directSpeed);
        directSpeed = directSpeeds[(idx + 1) % directSpeeds.length];
        const strong = this.btnDirectTtsSpeed.querySelector("strong");
        if (strong) strong.textContent = `${directSpeed}×`;
        else this.btnDirectTtsSpeed.textContent = `${directSpeed}×`;
        if (this.activeAudio) {
          this.activeAudio.playbackRate = directSpeed;
          this.activeAudio.preservesPitch = true;
        }
        this.showToast(`Vitesse : ${directSpeed}x`);
      });
    }

    this.btnListenDirect?.addEventListener("click", () => {
      const text = (this.translateTgtText?.value || this.translateTgtText?.textContent || "").trim();
      const tgt = this.selectTgtLang?.value || "dyu";
      if (text) this.playTranslationAudio(text, tgt, directSpeed);
    });
  }

  // =====================================================================
  // SIDEBAR & SESSIONS
  // =====================================================================
  openSidebar() {
    this.sidebar.classList.add("open");
    this.sidebarOverlay.classList.add("open");
  }

  closeSidebar() {
    this.sidebar.classList.remove("open");
    this.sidebarOverlay.classList.remove("open");
  }

  renderSidebar() {
    const profile = getProfile(this.profileId);
    if (!profile) return;
    const sessions = profile.sessions || [];

    if (this.sidebarProfileMeta) {
      const n = sessions.length;
      this.sidebarProfileMeta.textContent = `${n} conversation${n !== 1 ? "s" : ""}`;
    }

    this.sessionsList.innerHTML = "";

    if (sessions.length === 0) {
      const empty = document.createElement("div");
      empty.style.cssText = "padding: 1rem 0.75rem; font-size: 0.8rem; color: var(--text-dim); text-align: center;";
      empty.textContent = "Aucune conversation";
      this.sessionsList.appendChild(empty);
      return;
    }

    sessions.forEach(session => {
      const item = document.createElement("div");
      item.className = "session-item" + (session.id === this.currentSessionId ? " active" : "");
      const msgCount = (session.messages ? session.messages.length : (session.messageCount || 0));
      const countLabel = msgCount > 0 ? `${msgCount} msg · ` : "";
      item.innerHTML = `
        <span class="session-item-icon">💬</span>
        <div class="session-item-body">
          <div class="session-item-title">${this.escapeHtml(session.title)}</div>
          <div class="session-item-meta">${countLabel}${this.formatDate(session.createdAt)}</div>
        </div>
        <button class="session-item-del" title="Supprimer" data-id="${session.id}">🗑</button>
      `;
      item.addEventListener("click", (e) => {
        if (e.target.closest(".session-item-del")) return;
        this.loadSession(session.id);
        this.closeSidebar();
      });
      item.querySelector(".session-item-del").addEventListener("click", (e) => {
        e.stopPropagation();
        this.askDeleteSession(session.id);
      });
      this.sessionsList.appendChild(item);
    });
  }

  newConversation() {
    // Si la session courante est déjà vide et toute neuve, inutile d'en créer une autre
    if (this.currentSession && (!this.currentSession.messages || this.currentSession.messages.length === 0) && this.currentSession.title === "Nouvelle conversation") {
      this.clearMessages();
      this.chatInput.focus();
      return;
    }
    const session = createSession(this.profileId, "Nouvelle conversation", "fr->dyu");
    if (!session) return;
    this.profile = getProfile(this.profileId);
    this.currentSessionId = session.id;
    this.currentSession = session;
    this.clearMessages();
    this.updateHeaderTitle("Nouvelle conversation");
    this.setConversationMode("fr->dyu", false);
    this.renderSidebar();
    this.chatInput.focus();
  }

  loadSession(sessionId) {
    const profile = getProfile(this.profileId);
    const session = (profile?.sessions || []).find(s => s.id === sessionId);
    if (!session) return;
    this.profile = profile;
    this.currentSessionId = sessionId;
    this.currentSession = session;

    // Arrêter tout audio en cours de lecture
    if (this.activeAudio) {
      try { this.activeAudio.pause(); } catch (e) { }
      this.activeAudio = null;
    }

    // Réinitialise l'affichage
    this.clearMessages();
    this.updateHeaderTitle(session.title || "Conversation");
    this.setConversationMode(session.mode || "fr->dyu", false);
    this.renderSidebar();

    // Restaurer l'historique des messages sauvegardés de cette session
    const messages = session.messages || [];
    if (messages.length > 0) {
      if (this.welcomeHero) this.welcomeHero.style.display = "none";
      messages.forEach(msg => {
        this.appendMessage(msg.sender, msg.text, msg.canPlayAudio, null, false, msg.meta || null);
      });
      // Scroll vers le bas
      setTimeout(() => {
        if (this.messagesContainer) {
          this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
        }
      }, 50);
    }
  }

  bindWelcomeModes() {
    const container = document.getElementById("welcome-modes-grid");
    if (!container) return;
    container.querySelectorAll(".welcome-mode-card").forEach((card) => {
      card.addEventListener("click", () => {
        const mode = card.dataset.mode;
        if (mode) {
          this.setConversationMode(mode, true);
          this.chatInput.focus();
        }
      });
    });
  }

  setConversationMode(mode, notify = false) {
    const validModes = ["fr->dyu", "dyu->fr"];
    if (!validModes.includes(mode)) mode = "fr->dyu";
    this.currentMode = mode;

    if (this.currentSessionId && this.profileId) {
      setSessionMode(this.profileId, this.currentSessionId, mode);
      if (this.currentSession) this.currentSession.mode = mode;
    }

    const modeLabels = {
      // voice = langue du micro pour le STT vocal (dyu par défaut).
      "fr->dyu": { icon: "🇫🇷 ➔ 🗣️", label: "Français ➔ Dioula", hint: "Écrivez en Français (Kouman répondra en Dioula)...", voice: "dyu" },
      "dyu->fr": { icon: "🗣️ ➔ 🇫🇷", label: "Dioula ➔ Français", hint: "Sɛbɛn kɛ dioulakan na (Kouman répondra en Français)...", voice: "dyu" },
    };

    const cfg = modeLabels[mode];

    // Header badge
    if (this.chatModeIcon) this.chatModeIcon.textContent = cfg.icon;
    if (this.chatModeLabel) this.chatModeLabel.textContent = cfg.label;

    // Dropdown active item
    this.chatModeDropdown?.querySelectorAll(".mode-dropdown-item").forEach((it) => {
      it.classList.toggle("active", it.dataset.mode === mode);
    });

    // Welcome cards active item
    const welcomeGrid = document.getElementById("welcome-modes-grid");
    welcomeGrid?.querySelectorAll(".welcome-mode-card").forEach((c) => {
      c.classList.toggle("active", c.dataset.mode === mode);
    });

    // Input placeholder
    if (this.chatInput) {
      this.chatInput.placeholder = cfg.hint;
    }

    // Default voice lang for mic
    this.voiceLang = cfg.voice;
    if (this.btnVoiceLang) {
      const isDyu = this.voiceLang === "dyu";
      this.btnVoiceLang.textContent = isDyu ? "🗣️" : "🇫🇷";
      this.btnVoiceLang.title = isDyu
        ? "Micro : Dioula (cliquer pour passer en Français)"
        : "Micro : Français (cliquer pour passer en Dioula)";
    }

    if (notify) {
      this.showToast(`Mode activé : ${cfg.label}`);
    }

    // Actualise les suggestions de questions selon la langue choisie
    this.renderSuggestions();
  }

  clearMessages() {
    // 1. Supprime toutes les bulles de messages existantes (conversation en cours)
    const messageRows = this.messagesContainer.querySelectorAll(".message-row, .thinking-bubble, .date-separator");
    messageRows.forEach((row) => row.remove());

    // 2. Si le welcomeHero a été détaché du DOM, le réinsérer au début
    if (this.welcomeHero && !this.messagesContainer.contains(this.welcomeHero)) {
      this.messagesContainer.prepend(this.welcomeHero);
    }

    // 3. Réactiver et mettre à jour le welcome hero
    if (this.welcomeHero) {
      this.welcomeHero.style.display = "flex";
      const usernameSpan = this.welcomeHero.querySelector("#welcome-username");
      if (usernameSpan && this.profile) {
        usernameSpan.textContent = this.profile.name;
      }
      this.bindWelcomeModes();
      this.renderSuggestions();
    }
  }

  updateHeaderTitle(title) {
    if (this.headerConvName) this.headerConvName.textContent = title;
  }

  askDeleteSession(sessionId) {
    this.pendingDeleteSessionId = sessionId;
    this.modalDeleteConv.classList.add("open");
  }

  confirmDeleteSession() {
    if (!this.pendingDeleteSessionId) return;
    const delId = this.pendingDeleteSessionId;
    const wasActive = delId === this.currentSessionId;
    deleteSession(this.profileId, delId);
    this.deleteSessionOnServer(delId);
    this.pendingDeleteSessionId = null;
    this.modalDeleteConv.classList.remove("open");
    this.profile = getProfile(this.profileId);
    this.renderSidebar();

    if (wasActive) {
      const profile = getProfile(this.profileId);
      const sessions = profile?.sessions || [];
      if (sessions.length > 0) this.loadSession(sessions[0].id);
      else this.newConversation();
    }
  }

  logout() {
    this.destroy();
    localStorage.removeItem("kouma_jwt");
    localStorage.removeItem("kouma_active_profile");
    document.getElementById("app-container").style.display = "none";
    const loginScreen = document.getElementById("login-screen");
    loginScreen.style.display = "flex";
    loginScreen.style.visibility = "visible";
    loginScreen.style.animation = "";
    new LoginScreen((profileId) => {
      document.getElementById("app-container").style.display = "flex";
      window.koumanApp = new KoumanApp(profileId);
    });
  }

  /**
   * Nettoie les ressources de cette instance (micro, audio, listeners).
   * Appelé avant de recréer une nouvelle instance KoumanApp.
   */
  destroy() {
    // Arrêter l'enregistrement si actif
    if (this.mediaRecorder && this.isRecording) {
      try { this.mediaRecorder.stop(); } catch (e) { }
    }
    // Arrêter l'audio si en cours
    if (this.activeAudio) {
      try { this.activeAudio.pause(); } catch (e) { }
      this.activeAudio = null;
    }
    this.isProcessingVoice = false;
    this.isRecording = false;
  }

  formatDate(ts) {
    const d = new Date(ts);
    const now = new Date();
    const diffMs = now - d;
    if (diffMs < 60000) return "À l'instant";
    if (diffMs < 3600000) return `${Math.floor(diffMs / 60000)} min`;
    if (diffMs < 86400000) return `${Math.floor(diffMs / 3600000)} h`;
    return d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
  }

  escapeHtml(str) {
    return String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  // =====================================================================
  // TABS & SETTINGS
  // =====================================================================
  switchTab(tab) {
    if (tab === "chat") {
      this.tabChat.classList.add("active"); this.tabTranslate.classList.remove("active");
      this.paneChat.classList.add("active"); this.paneTranslate.classList.remove("active");
    } else {
      this.tabChat.classList.remove("active"); this.tabTranslate.classList.add("active");
      this.paneChat.classList.remove("active"); this.paneTranslate.classList.add("active");
    }
  }

  getHeaders(extra = {}) {
    const headers = { ...extra };
    if (this.apiKey) headers["X-API-Key"] = this.apiKey;
    if (this.jwtToken) headers["Authorization"] = `Bearer ${this.jwtToken}`;
    return headers;
  }

  updateTokenBadge(balance) {
    if (balance === undefined || balance === null) return;
    const fmt = balance >= 1000 ? `${(balance / 1000).toFixed(1).replace(/\.0$/, "")}k` : String(balance);
    if (this.headerTokenBalance) this.headerTokenBalance.textContent = fmt;
    const elBal = document.getElementById("settings-token-balance");
    if (elBal) elBal.textContent = Number(balance).toLocaleString("fr-FR");
  }

  async refreshAccountStats() {
    const nameEl = document.getElementById("settings-user-name");
    const emailEl = document.getElementById("settings-user-email");
    const badgeEl = document.getElementById("settings-auth-badge");
    if (nameEl) nameEl.textContent = this.profile?.name || "Profil";
    if (emailEl) emailEl.textContent = this.profile?.email || "Profil local";
    if (badgeEl) badgeEl.textContent = authProviderLabel(this.profile?.authProvider);

    if (!this.jwtToken) return;
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/auth/me`, { headers: this.getHeaders() });
      if (!res.ok) return;
      const data = await res.json();
      if (data.user) {
        this.updateTokenBadge(data.user.token_balance);
        const usedEl = document.getElementById("settings-tokens-used");
        if (usedEl) usedEl.textContent = Number(data.user.tokens_used || 0).toLocaleString("fr-FR");
        if (nameEl) nameEl.textContent = data.user.name;
        if (emailEl) emailEl.textContent = data.user.email || "Profil local synchronisé";
        if (badgeEl) badgeEl.textContent = authProviderLabel(data.user.auth_provider);
      }
      this.renderLinkedAccounts(data.linked_accounts || []);
    } catch { }
  }

  renderLinkedAccounts(accounts) {
    const list = document.getElementById("linked-accounts-list");
    if (!list) return;
    list.innerHTML = "";
    if (!accounts.length) {
      list.innerHTML = `<div class="text-[10px] text-on-surface-variant italic">La connexion Kouman est déjà configurée.</div>`;
      return;
    }
    accounts.forEach((acc) => {
      const row = document.createElement("div");
      row.className = "flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-lg bg-surface-container-lowest border border-outline-variant/20 text-xs";
      row.innerHTML = `
        <div class="min-w-0">
          <span class="font-bold uppercase text-[10px] text-primary mr-1.5">${this.escapeHtml(acc.provider)}</span>
          <span class="font-medium text-on-surface truncate">${this.escapeHtml(acc.account_label || acc.external_id)}</span>
          ${acc.token_preview ? `<span class="text-[10px] text-on-surface-variant ml-1">(${this.escapeHtml(acc.token_preview)})</span>` : ""}
        </div>
        ${acc.provider !== "google" ? `<button class="text-error hover:underline text-[11px] font-semibold" data-unlink="${acc.id}">Retirer</button>` : `<span class="text-[10px] text-emerald-600 font-bold">Actif</span>`}
      `;
      row.querySelector("[data-unlink]")?.addEventListener("click", () => this.unlinkProviderAccount(acc.id));
      list.appendChild(row);
    });
  }

  async linkProviderAccount() {
    if (!this.jwtToken) {
      this.showToast("⚠️ Reconnectez-vous pour lier un compte", "warning");
      return;
    }
    const provider = document.getElementById("select-link-provider")?.value || "openrouter";
    const label = document.getElementById("input-link-label")?.value.trim() || "";
    const tokenInput = document.getElementById("input-link-token");
    const tokenVal = tokenInput?.value.trim() || "";
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/accounts/link`, {
        method: "POST",
        headers: this.getHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ provider, account_label: label, token_value: tokenVal }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error?.message || "Erreur liaison");
      if (tokenInput) tokenInput.value = "";
      if (data.account?.generated_key) {
        this.apiKey = data.account.generated_key;
        localStorage.setItem("kouma_api_key", this.apiKey);
        alert(`Clé API Kouman générée et liée à votre compte :\n\n${data.account.generated_key}\n\nCopiez-la, elle ne sera plus affichée en clair.`);
      } else {
        this.showToast(`✅ Compte ${provider.toUpperCase()} lié pour vos tokens`);
      }
      this.renderLinkedAccounts(data.linked_accounts || []);
    } catch (err) {
      this.showToast(`⚠️ ${err.message}`, "warning");
    }
  }

  async unlinkProviderAccount(accountId) {
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/accounts/${accountId}`, {
        method: "DELETE",
        headers: this.getHeaders(),
      });
      if (res.ok) {
        const data = await res.json();
        this.renderLinkedAccounts(data.linked_accounts || []);
        this.showToast("Compte dissocié");
      }
    } catch { }
  }

  async syncSessionsFromServer() {
    if (!this.jwtToken) return;
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/sessions`, { headers: this.getHeaders() });
      if (!res.ok) return;
      const data = await res.json();
      const serverSessions = data.sessions || [];
      const profiles = loadProfiles();
      const prof = profiles[this.profileId];
      if (!prof) return;
      const localMap = new Map((prof.sessions || []).map((s) => [s.id, s]));
      const latestServerSession = [...serverSessions]
        .filter((session) => (session.messages || []).length)
        .sort((a, b) => (b.updated_at || b.created_at || 0) - (a.updated_at || a.created_at || 0))[0];
      const latestServerAt = latestServerSession
        ? (latestServerSession.updated_at || latestServerSession.created_at || 0) * 1000
        : 0;
      const currentSessionAt = this.currentSession?.updatedAt || this.currentSession?.createdAt || 0;
      const shouldOpenServerSession = !this.currentSession?.messages?.length || latestServerAt > currentSessionAt;
      let changed = false;
      serverSessions.forEach((srv) => {
        const existing = localMap.get(srv.session_id);
        const serverUpdatedAt = (srv.updated_at || srv.created_at || 0) * 1000;
        const localUpdatedAt = existing?.updatedAt || existing?.createdAt || 0;
        const serverMessageCount = (srv.messages || []).length;
        const localMessageCount = (existing?.messages || []).length;
        if (
          !existing
          || serverMessageCount > localMessageCount
          || (serverMessageCount === localMessageCount && serverUpdatedAt >= localUpdatedAt)
        ) {
          localMap.set(srv.session_id, {
            id: srv.session_id,
            title: srv.title || "Nouvelle conversation",
            mode: srv.tgt_lang ? `${srv.lang || "dyu"}->${srv.tgt_lang}` : "fr->dyu",
            createdAt: (srv.created_at || Date.now() / 1000) * 1000,
            updatedAt: serverUpdatedAt,
            messages: srv.messages || [],
            messageCount: (srv.messages || []).length,
          });
          changed = true;
        }
      });
      if (changed) {
        prof.sessions = Array.from(localMap.values()).sort(
          (a, b) => (b.updatedAt || b.createdAt || 0) - (a.updatedAt || a.createdAt || 0)
        );
        saveProfiles(profiles);
        this.profile = prof;
        this.renderSidebar();
      }
      // Un nouvel appareil démarre avec un brouillon vide : ouvrir la session distante la plus récente.
      if (shouldOpenServerSession && latestServerSession) {
        const latestLocal = localMap.get(latestServerSession.session_id);
        if (latestLocal?.messages?.length) this.loadSession(latestServerSession.session_id);
      }
      // Réconcilier les messages créés hors ligne une fois le serveur joignable.
      localMap.forEach((session) => {
        const remote = serverSessions.find((srv) => srv.session_id === session.id);
        const remoteUpdatedAt = remote ? (remote.updated_at || remote.created_at || 0) * 1000 : 0;
        const remoteMessageCount = (remote?.messages || []).length;
        if (
          (session.messages || []).length
          && (
            !remote
            || session.messages.length > remoteMessageCount
            || (session.updatedAt || session.createdAt || 0) > remoteUpdatedAt
          )
        ) {
          this.syncSessionToServer(session);
        }
      });
    } catch { }
  }

  syncSessionToServer(session) {
    if (!this.jwtToken || !session) return Promise.resolve();
    const [lang, tgt_lang] = (session.mode || "fr->dyu").split("->");
    const snapshot = {
      session_id: session.id,
      title: session.title || "Nouvelle conversation",
      lang: lang || "dyu",
      tgt_lang: tgt_lang || "dyu",
      messages: session.messages || [],
    };
    const previous = this._sessionSyncQueues.get(session.id) || Promise.resolve();
    const task = previous.catch(() => {}).then(async () => {
      const response = await fetch(`${this.apiUrl}/api/v1/sessions`, {
        method: "POST",
        headers: this.getHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(snapshot),
      });
      if (!response.ok) return;
      const saved = await response.json().catch(() => null);
      if (saved?.updated_at) {
        session.updatedAt = saved.updated_at * 1000;
        const profiles = loadProfiles();
        const profile = profiles[this.profileId];
        const storedSession = profile?.sessions?.find((item) => item.id === session.id);
        if (storedSession) {
          storedSession.updatedAt = session.updatedAt;
          saveProfiles(profiles);
        }
      }
    }).catch(() => {});
    this._sessionSyncQueues.set(session.id, task);
    task.finally(() => {
      if (this._sessionSyncQueues.get(session.id) === task) this._sessionSyncQueues.delete(session.id);
    });
    return task;
  }

  async deleteSessionOnServer(sessionId) {
    if (!this.jwtToken || !sessionId) return;
    try {
      await fetch(`${this.apiUrl}/api/v1/sessions/${encodeURIComponent(sessionId)}`, {
        method: "DELETE",
        headers: this.getHeaders(),
      });
    } catch { }
  }

  async checkHealth() {
    try {
      this.statusBadge.className = "badge-status loading";
      this.statusText.textContent = "...";
      const res = await fetch(`${this.apiUrl}/health`);
      if (!res.ok) throw new Error();
      const data = await res.json();
      this.statusBadge.className = "badge-status";
      this.statusText.textContent = `En ligne`;
      if (data.llm_model && this.statLlmName) this.statLlmName.textContent = data.llm_model;
      if (data.translator?.base_model) {
        const transName = `${data.translator.base_model} (NLLB)`;
        if (this.stepMtInModel) this.stepMtInModel.textContent = transName;
        if (this.stepMtOutModel) this.stepMtOutModel.textContent = transName;
      }
      if (data.audio?.stt_model && this.stepSttModel) {
        this.stepSttModel.textContent = `${data.audio.stt_model} (Whisper)`;
      }
      if (data.audio?.tts_model && this.stepTtsModel) {
        this.stepTtsModel.textContent = `${data.audio.tts_model} (${data.audio.tts_speaker || "Voix"})`;
      }
    } catch {
      this.statusBadge.className = "badge-status error";
      this.statusText.textContent = "Hors ligne";
    }
  }

  // =====================================================================
  // SUGGESTIONS DE QUESTIONS (Épurées & Modernes)
  // =====================================================================
  renderSuggestions() {
    if (!this.welcomeChipsContainer) return;
    this.welcomeChipsContainer.innerHTML = "";

    // Masque la barre de test horizontale si présente
    if (this.scenariosQuickBar) {
      this.scenariosQuickBar.classList.add("hidden");
    }

    // Détermine la langue des suggestions selon le mode actif
    const isDyuInput = this.currentMode === "dyu->fr";
    const list = isDyuInput ? SUGGESTIONS_PROMPTS.dyu : SUGGESTIONS_PROMPTS.fr;

    if (typeof this._suggestionIndex !== "number") this._suggestionIndex = 0;
    const count = 4;
    const start = this._suggestionIndex % list.length;
    let selected = list.slice(start, start + count);
    if (selected.length < count) {
      selected = selected.concat(list.slice(0, count - selected.length));
    }

    selected.forEach((item) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "suggestion-card";
      card.innerHTML = `
        <span class="suggestion-icon">${item.icon}</span>
        <div class="suggestion-body">
          <div class="suggestion-cat">${item.cat}</div>
          <div class="suggestion-text">${item.text}</div>
        </div>
      `;
      card.addEventListener("click", () => {
        this.chatInput.value = item.text;
        this.chatInput.focus();
        this.chatInput.scrollIntoView({ behavior: "smooth", block: "center" });
      });
      this.welcomeChipsContainer.appendChild(card);
    });
  }

  rotateSuggestions() {
    this._suggestionIndex = (this._suggestionIndex || 0) + 4;
    this.renderSuggestions();
  }

  // Alias pour rétrocompatibilité
  renderScenarios() {
    this.renderSuggestions();
  }

  injectScenarioBidi(item) {
    const isTranslateTab = this.paneTranslate.classList.contains("active");
    if (isTranslateTab) {
      this.selectSrcLang.value = item.src_lang;
      this.selectTgtLang.value = item.tgt_lang;
      this.translateSrcText.value = item.text;
      this.translateTgtText.value = "";
      this.translateTimeIndicator.textContent = `Réf : ${item.ref}`;
      this.runDirectTranslate();
    } else {
      this.chatInputLang = item.src_lang;
      this.chatInput.value = item.text;
      this.chatInput.focus();
    }
  }

  // =====================================================================
  // CANCEL / ABORT HELPERS
  // =====================================================================
  _showCancelBtn() {
    this.btnCancelRequest?.classList.remove("hidden");
  }

  _hideCancelBtn() {
    this.btnCancelRequest?.classList.add("hidden");
  }

  _cancelRequest() {
    if (this._currentAbortController) {
      this._currentAbortController.abort();
      this._currentAbortController = null;
    }
    // Annule aussi l'enregistrement vocal en cours
    if (this.isRecording) this.stopVoiceRecording();
    this._hideCancelBtn();
    this.btnSend.disabled = false;
    this.isProcessingVoice = false;
    this.showToast("⛔ Requête annulée");
    this.inspectorStatusBadge.textContent = "Annulé";
  }

  // =====================================================================
  // CHAT TEXT
  // =====================================================================
  async sendTextMessage() {
    const text = this.chatInput.value.trim();
    if (this.pendingImageFile) {
      await this.analyzeAttachedImage(text);
      return;
    }
    if (this.isImageGenMode && text) {
      await this.generateImageFromPrompt(text);
      return;
    }
    if (!text) return;

    // Déverrouiller le contexte audio lors de l'interaction utilisateur directe
    this.unlockAudioAutoplay();

    // Cacher le welcome hero
    if (this.welcomeHero) this.welcomeHero.style.display = "none";

    this.appendMessage("user", text, false, null, true);
    this.chatInput.value = "";
    this.btnSend.disabled = true;
    this._currentAbortController = new AbortController();
    this._showCancelBtn();

    // Détection de consigne explicite dans le texte ("réponds en français" / "réponds en dioula")
    const lower = text.toLowerCase();
    let dynamicTgt = null;
    if (/\b(r[ée]ponds?|parle|dis(?:-moi)?|explique)\s+(?:-moi\s+)?(?:en\s+)?français\b/i.test(lower) || /\b(?:en\s+)?français\s*(?:svp|s['’]il te plaît)?$/i.test(lower)) {
      dynamicTgt = "fr";
    } else if (/\b(r[ée]ponds?|parle|dis(?:-moi)?|explique|kouman)\s+(?:-moi\s+)?(?:en\s+)?(?:dioula|dyu|jula)\b/i.test(lower) || /\b(a\s+f[ɔo]|kouman)\s+(?:dioula|jula|dioulakan|tubabukan)\b/i.test(lower) || /\b(?:en\s+)?(?:dioula|dyu|jula)\s*(?:svp|s['’]il te plaît)?$/i.test(lower)) {
      dynamicTgt = lower.includes("tubabukan") ? "fr" : "dyu";
    }

    const [modeSrc, modeTgt] = (this.currentMode || "fr->dyu").split("->");

    if (dynamicTgt && dynamicTgt !== modeTgt) {
      const candidateMode = `${modeSrc}->${dynamicTgt}`;
      if (["fr->dyu", "dyu->fr"].includes(candidateMode)) {
        this.setConversationMode(candidateMode, false);
      }
      this.showToast(`Langue de réponse : ${dynamicTgt === "fr" ? "Français 🇫🇷" : "Dioula 🗣️"}`);
    }

    const effectiveTgt = dynamicTgt || modeTgt || "dyu";

    // Auto-detect langue du message
    const isDyuInput = /[ɛɔɲŋ]/i.test(text) || /\b(aw|ni|sɔgɔma|tile|wula|su|kɛnɛ|baa|dɔn|taa|sugu|san|di|wa|ce|kosɛbɛ|i|an|u|ka)\b/i.test(text);
    const lang = this.chatInputLang || (isDyuInput ? "dyu" : modeSrc);
    this.chatInputLang = null;

    // Mise à jour du titre de la session (premier message)
    if (this.currentSession && (!this.currentSession.messages || this.currentSession.messages.length <= 1)) {
      const title = text.length > 40 ? text.slice(0, 40) + "…" : text;
      updateSessionTitle(this.profileId, this.currentSessionId, title);
      this.profile = getProfile(this.profileId);
      this.currentSession = (this.profile.sessions || []).find(s => s.id === this.currentSessionId);
      this.updateHeaderTitle(title);
      this.renderSidebar();
    } else {
      updateSessionTitle(this.profileId, this.currentSessionId, this.currentSession?.title || "Conversation");
    }
    // Le message utilisateur doit déjà être durable, même si la génération échoue ou que l'app se ferme.
    await this.syncSessionToServer(this.currentSession);

    // Reset inspector
    if (this.inspectorStatusBadge) {
      this.inspectorStatusBadge.className = "inspector-badge processing";
      this.inspectorStatusBadge.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-current animate-ping"></span><span>Traitement...</span>`;
    }
    if (this.statTotalMs) this.statTotalMs.textContent = "...";
    if (this.stepSttText) this.stepSttText.textContent = `⌨️ « ${text} »`;
    if (this.statSttMs) this.statSttMs.textContent = "0 ms";
    if (this.stepMtInText) this.stepMtInText.textContent = lang === "fr" ? "Message en français (pivot direct)" : "Traduction vers pivot français en cours...";
    if (this.stepLlmText) this.stepLlmText.textContent = "Génération LLM en cours...";
    if (this.stepMtOutText) this.stepMtOutText.textContent = "En attente...";
    if (this.stepTtsText) this.stepTtsText.textContent = "En attente...";
    const t0 = performance.now();
    this.showThinkingIndicator("Kouman réfléchit...");

    try {
      const response = await fetch(`${this.apiUrl}/api/v1/chat?debug=true`, {
        method: "POST",
        headers: this.getHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ session_id: this.currentSessionId, lang, tgt_lang: effectiveTgt, message: text }),
        signal: this._currentAbortController?.signal,
      });

      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        const error = new Error(err.error?.message || `Erreur serveur (${response.status})`);
        error.code = err.error?.code;
        throw error;
      }

      const data = await response.json();
      this.hideThinkingIndicator();
      if (data.token_balance !== undefined && data.token_balance !== null) {
        this.updateTokenBadge(data.token_balance);
      }
      const elapsed = Math.round(performance.now() - t0);
      const replyLang = data.lang || effectiveTgt;
      if (replyLang !== effectiveTgt) {
        this.showToast("La traduction dioula était incomplète. La réponse complète s'affiche en français.", "warning");
      }
      const canPlayAudio = replyLang === "dyu";
      const botMeta = {
        lang: replyLang,
        frSubtext: replyLang === "dyu" && data.debug?.fr_reply ? data.debug.fr_reply : "",
      };
      const { playerEl } = this.appendMessage("bot", data.reply, canPlayAudio, null, true, botMeta);
      this.updateInspectorFromDebug(data.debug, elapsed, lang, text, data.reply);
      // Le chat écrit conserve la lecture automatique; la synthèse rapide s'exécute ensuite.
      if (canPlayAudio && playerEl) {
        setTimeout(() => playerEl.playAudio(true), 120);
      }

    } catch (err) {
      this.hideThinkingIndicator();
      if (err.name === "AbortError") {
        if (this.inspectorStatusBadge) {
          this.inspectorStatusBadge.className = "inspector-badge idle";
          this.inspectorStatusBadge.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-current"></span><span>Annulé</span>`;
        }
      } else {
        this.appendMessage("bot", `⚠️ ${err.message}`, false, null, false);
        if (this.inspectorStatusBadge) {
          this.inspectorStatusBadge.className = "inspector-badge error";
          this.inspectorStatusBadge.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-current"></span><span>Erreur</span>`;
        }
      }
    } finally {
      this.hideThinkingIndicator();
      this._currentAbortController = null;
      this._hideCancelBtn();
      this.btnSend.disabled = false;
    }
  }

  /** Déverrouille la politique d'autoplay du navigateur lors d'une interaction utilisateur */
  unlockAudioAutoplay() {
    if (this._audioUnlocked) return;
    try {
      if (!this._silentAudio) {
        this._silentAudio = new Audio("data:audio/wav;base64,UklGRigAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQQAAAAAAP8A");
      }
      this._silentAudio.play().then(() => {
        this._audioUnlocked = true;
      }).catch(() => { });
    } catch { }
  }

  // =====================================================================
  // VOICE RECORDING
  // =====================================================================
  async toggleVoiceRecording() {
    // Déverrouiller l'accès audio dès le clic utilisateur
    this.unlockAudioAutoplay();

    // Verrou strict : ignorer tout clic pendant le démarrage, l'arrêt ou le traitement
    if (this.isProcessingVoice || this.isStartingRecording || this.isStoppingRecording) return;
    if (this.isRecording) {
      this.stopVoiceRecording();
    } else {
      await this.startVoiceRecording();
    }
  }

  async startVoiceRecording() {
    // Double sécurité : si déjà actif ou en démarrage, on abandonne
    if (this.isRecording || this.isStartingRecording || this.isProcessingVoice) return;
    this.isStartingRecording = true;
    this.btnRecord.disabled = true;
    this.btnRecord.style.pointerEvents = "none";
    this.micIcon.textContent = "⏳";

    try {
      // Contraintes optimisées pour la reconnaissance vocale
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          sampleRate: { ideal: 16000 },
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        }
      });

      // Si l'utilisateur ou le système a annulé entre-temps
      if (!this.isStartingRecording) {
        stream.getTracks().forEach(t => t.stop());
        return;
      }

      this._currentStream = stream;
      this._audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const source = this._audioCtx.createMediaStreamSource(stream);
      this._analyser = this._audioCtx.createAnalyser();
      this._analyser.fftSize = 256;
      source.connect(this._analyser);
      this._vuData = new Uint8Array(this._analyser.frequencyBinCount);
      this._startVuMeter();

      this.audioChunks = [];
      this._recordingStart = Date.now();

      const recorderOptions = {};
      if (MediaRecorder.isTypeSupported("audio/webm;codecs=opus")) {
        recorderOptions.mimeType = "audio/webm;codecs=opus";
        recorderOptions.audioBitsPerSecond = 64000;
      }
      const recorder = new MediaRecorder(stream, recorderOptions);
      this.mediaRecorder = recorder;

      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) this.audioChunks.push(e.data);
      };

      let hasHandledStop = false;
      recorder.onstop = () => {
        // Empêcher toute double exécution de onstop (trigger fantôme de track.stop())
        if (hasHandledStop) return;
        hasHandledStop = true;

        // Détacher immédiatement les listeners pour éviter les triggers parasites
        recorder.onstop = null;
        recorder.ondataavailable = null;

        this._stopVuMeter();
        const durationMs = Date.now() - this._recordingStart;
        const mimeType = recorder.mimeType || "audio/webm";
        const chunks = this.audioChunks.slice();
        this.audioChunks = []; // Vider immédiatement pour empêcher les ré-envois

        // Arrêter proprement les pistes audio après avoir détaché le listener
        try {
          stream.getTracks().forEach(t => t.stop());
        } catch (e) { }
        this._currentStream = null;

        if (durationMs < 500 || chunks.length === 0) {
          this.showToast("⚠️ Enregistrement trop court, réessayez", "warning");
          this.isRecording = false;
          this.isStoppingRecording = false;
          this.btnRecord.disabled = false;
          this.btnRecord.style.pointerEvents = "";
          this.btnRecord.classList.remove("recording");
          this.micIcon.textContent = "🎙️";
          return;
        }

        const audioBlob = new Blob(chunks, { type: mimeType });
        if (this._avgVolume < 10) {
          this.showToast("⚠️ Volume très faible — rapprochez-vous du micro", "warning");
        }
        this.sendVoiceMessage(audioBlob);
      };

      recorder.start(250); // chunks réguliers
      this.isRecording = true;
      this.isStartingRecording = false;
      this.btnRecord.disabled = false;
      this.btnRecord.style.pointerEvents = "";
      this.btnRecord.classList.add("recording");
      this.micIcon.textContent = "⏹️";
      const langLabel = this.voiceLang === "fr" ? "Français 🇫🇷" : "Dioula 🗣️";
      this.showToast(`🎙️ Parlez clairement en ${langLabel}…`);
    } catch (err) {
      alert("Impossible d'accéder au micro : " + err.message);
      this.isRecording = false;
      this.isStartingRecording = false;
      this.isStoppingRecording = false;
      this.btnRecord.disabled = false;
      this.btnRecord.style.pointerEvents = "";
      this.btnRecord.classList.remove("recording");
      this.micIcon.textContent = "🎙️";
    }
  }

  /** Affiche un indicateur visuel du niveau sonore sur le bouton micro */
  _startVuMeter() {
    this._avgVolume = 0;
    this._vuSamples = 0;
    this._vuInterval = setInterval(() => {
      if (!this._analyser) return;
      this._analyser.getByteFrequencyData(this._vuData);
      const avg = this._vuData.reduce((a, b) => a + b, 0) / this._vuData.length;
      this._avgVolume = ((this._avgVolume * this._vuSamples) + avg) / (this._vuSamples + 1);
      this._vuSamples++;
      // Couleur du bouton : vert si bon niveau, orange si faible, rouge si trop fort
      if (this.btnRecord) {
        const pct = Math.min(avg / 128, 1);
        if (avg < 5) {
          this.btnRecord.style.boxShadow = "0 0 0 3px rgba(239,68,68,0.5)";  // rouge = rien
        } else if (avg < 30) {
          this.btnRecord.style.boxShadow = "0 0 0 3px rgba(245,158,11,0.5)"; // orange = faible
        } else {
          this.btnRecord.style.boxShadow = `0 0 0 ${3 + pct * 8}px rgba(34,197,94,0.4)`; // vert = OK
        }
      }
    }, 100);
  }

  _stopVuMeter() {
    if (this._vuInterval) clearInterval(this._vuInterval);
    if (this._audioCtx) { this._audioCtx.close().catch(() => { }); this._audioCtx = null; }
    if (this.btnRecord) this.btnRecord.style.boxShadow = "";
  }

  stopVoiceRecording() {
    if (!this.mediaRecorder || !this.isRecording || this.isStoppingRecording) return;
    this.isStoppingRecording = true;
    this.isRecording = false;
    this.btnRecord.disabled = true;
    this.btnRecord.style.pointerEvents = "none";
    this.btnRecord.classList.remove("recording");
    this.micIcon.textContent = "⏳";

    try {
      if (this.mediaRecorder.state !== "inactive") {
        this.mediaRecorder.stop();
      }
    } catch (e) {
      console.warn("Erreur stop MediaRecorder:", e);
      this.isStoppingRecording = false;
      this.btnRecord.disabled = false;
      this.btnRecord.style.pointerEvents = "";
      this.micIcon.textContent = "🎙️";
    }
  }

  async sendVoiceMessage(audioBlob) {
    // Guard anti-double-envoi : on rejette si un envoi est déjà en cours
    if (this.isProcessingVoice) return;
    this.isProcessingVoice = true;

    // Verrouiller les contrôles pendant tout le pipeline vocal
    this.btnRecord.disabled = true;
    this.btnRecord.style.pointerEvents = "none";
    this.btnRecord.style.opacity = "0.5";
    this.btnSend.disabled = true;

    if (this.welcomeHero) this.welcomeHero.style.display = "none";
    // Placeholder temporaire non sauvegardé dans l'historique
    this.appendMessage("user", "🎤 [Audio vocal envoyé, transcription en cours...]", false, null, false);
    const [modeSrc, modeTgt] = (this.currentMode || "fr->dyu").split("->");
    const rate = parseFloat(this.selectRate?.value) || 1.0;
    const lang = this.voiceLang || modeSrc;
    const tgt_lang = modeTgt || "dyu";
    const ext = audioBlob.type.includes("webm") ? "webm" : (audioBlob.type.includes("mp4") ? "mp4" : "wav");
    const formData = new FormData();
    formData.append("session_id", this.currentSessionId);
    formData.append("lang", lang);
    formData.append("tgt_lang", tgt_lang);
    formData.append("speaking_rate", rate);
    formData.append("file", audioBlob, `enregistrement.${ext}`);
    this._currentAbortController = new AbortController();
    this._showCancelBtn();
    if (this.inspectorStatusBadge) {
      this.inspectorStatusBadge.className = "inspector-badge processing";
      this.inspectorStatusBadge.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-current animate-ping"></span><span>Pipeline vocal...</span>`;
    }
    if (this.statTotalMs) this.statTotalMs.textContent = "...";
    if (this.stepSttText) this.stepSttText.textContent = "Transcription vocale Whisper ASR en cours...";
    if (this.stepMtInText) this.stepMtInText.textContent = "En attente de transcription...";
    if (this.stepLlmText) this.stepLlmText.textContent = "En attente...";
    if (this.stepMtOutText) this.stepMtOutText.textContent = "En attente...";
    if (this.stepTtsText) this.stepTtsText.textContent = "En attente...";
    const t0 = performance.now();
    this.showThinkingIndicator("Kouman écoute et réfléchit...");

    try {
      const response = await fetch(`${this.apiUrl}/api/v1/chat/voice?debug=true`, {
        method: "POST",
        headers: this.getHeaders(),
        body: formData,
        signal: this._currentAbortController?.signal,
      });
      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        const error = new Error(err.error?.message || `Erreur serveur vocal (${response.status})`);
        error.code = err.error?.code;
        throw error;
      }
      const data = await response.json();
      this.hideThinkingIndicator();
      const transcript = String(data.user_transcript || "").trim();
      if (!/[\p{L}\p{N}]/u.test(transcript)) {
        const error = new Error("Je n'ai pas reconnu de phrase. Rapprochez-vous du micro et réessayez.");
        error.code = "audio_inintelligible";
        throw error;
      }
      if (data.token_balance !== undefined && data.token_balance !== null) {
        this.updateTokenBadge(data.token_balance);
      }
      const elapsed = Math.round(performance.now() - t0);
      const lastUserMsg = this.messagesContainer.querySelector(".message-row.user:last-child .msg-text");
      const userTranscript = `🎙️ « ${transcript} »`;
      if (lastUserMsg) lastUserMsg.textContent = userTranscript;

      const replyLang = data.reply_lang || data.lang || tgt_lang;
      if (replyLang !== tgt_lang) {
        this.showToast("La traduction dioula était incomplète. La réponse complète s'affiche en français.", "warning");
      }

      // Si l'utilisateur a demandé oralement de changer la langue de réponse ("réponds en français" / "en dioula")
      if (replyLang === "fr" && modeTgt !== "fr") {
        const candidate = `${modeSrc}->fr`;
        if (["fr->dyu", "dyu->fr"].includes(candidate)) {
          this.setConversationMode(candidate, false);
        }
        this.showToast("Langue de réponse : Français 🇫🇷");
      } else if (replyLang === "dyu" && modeTgt !== "dyu") {
        const candidate = `${modeSrc}->dyu`;
        if (["fr->dyu", "dyu->fr"].includes(candidate)) {
          this.setConversationMode(candidate, false);
        }
        this.showToast("Langue de réponse : Dioula 🗣️");
      }

      // Sauvegarder la vraie transcription dans l'historique de la session
      const userMsgObj = {
        sender: "user",
        text: userTranscript,
        canPlayAudio: false,
        timestamp: Date.now()
      };
      addMessageToSession(this.profileId, this.currentSessionId, userMsgObj);
      if (this.currentSession) {
        if (!this.currentSession.messages) this.currentSession.messages = [];
        this.currentSession.messages.push(userMsgObj);
        this.currentSession.messageCount = this.currentSession.messages.length;
      }

      // Mise à jour du titre si premier échange de la conversation
      if (this.currentSession && (!this.currentSession.messages || this.currentSession.messages.length <= 2)) {
        const title = transcript.length > 40 ? transcript.slice(0, 40) + "…" : transcript;
        updateSessionTitle(this.profileId, this.currentSessionId, title);
        this.profile = getProfile(this.profileId);
        this.currentSession = (this.profile.sessions || []).find(s => s.id === this.currentSessionId);
        this.updateHeaderTitle(title);
        this.renderSidebar();
      }
      // Sauver la transcription avant de commencer la synthèse de la réponse.
      this.syncSessionToServer(this.currentSession);

      const canPlayAudio = !!data.audio_base64 || replyLang === "dyu";
      const botMeta = {
        lang: replyLang,
        frSubtext: replyLang === "dyu" && data.debug?.fr_reply ? data.debug.fr_reply : "",
      };

      // Ajoute le message bot avec son lecteur inline
      const { playerEl } = this.appendMessage("bot", data.reply_text, canPlayAudio, data.audio_base64, true, botMeta);
      this.updateInspectorFromVoice(data, elapsed);

      // Lecture vocale automatique de la réponse (Autoplay conversationnel)
      if (playerEl && (data.audio_base64 || canPlayAudio)) {
        setTimeout(() => playerEl.playAudio(true), 120);
      }
    } catch (err) {
      if (err.name === "AbortError") {
        const lastUserMsg = this.messagesContainer.querySelector(".message-row.user:last-child .msg-text");
        if (lastUserMsg && lastUserMsg.textContent.includes("en cours...")) {
          lastUserMsg.textContent = "🎤 [Annulé]";
        }
        if (this.inspectorStatusBadge) this.inspectorStatusBadge.textContent = "Annulé";
      } else {
        const lastUserMsg = this.messagesContainer.querySelector(".message-row.user:last-child .msg-text");
        if (lastUserMsg && lastUserMsg.textContent.includes("en cours...")) {
          lastUserMsg.textContent = err.code === "audio_inintelligible"
            ? "🎤 [Parole non reconnue — réessayez plus près du micro]"
            : "🎤 [Échec de l'envoi vocal]";
        }
        if (err.code !== "audio_inintelligible") {
          this.appendMessage("bot", `⚠️ ${err.message}`, false, null, false);
        } else {
          this.showToast(err.message, "warning");
        }
        if (this.inspectorStatusBadge) this.inspectorStatusBadge.textContent = "Erreur";
      }
    } finally {
      this.hideThinkingIndicator();
      this._currentAbortController = null;
      this._hideCancelBtn();
      this.isProcessingVoice = false;
      this.isStartingRecording = false;
      this.isStoppingRecording = false;
      this.btnRecord.disabled = false;
      this.btnRecord.style.pointerEvents = "";
      this.btnRecord.style.opacity = "";
      this.btnRecord.classList.remove("recording");
      this.btnSend.disabled = false;
      this.micIcon.textContent = "🎙️";
    }
  }

  // =========================================================================
  // MODE LIVE MAINS-LIBRES (CONTINUOUS HANDS-FREE VOICE CONVERSATION)
  // =========================================================================

  openLiveMode() {
    this.isLiveMode = true;
    this.isLivePaused = false;
    // En Mode Live, on s'assure que la langue d'écoute par défaut est bien le Dioula ("dyu")
    if (!this.liveVoiceMode) {
      this.liveVoiceMode = "dyu->fr"; // Vous en Dioula, Kouman répond en Français
    }
    if (this.modalLiveMode) {
      this.modalLiveMode.classList.remove("hidden");
      this.modalLiveMode.classList.add("open");
    }
    this.syncLiveLangDisplay();
    this.setLiveState("listening", "À vous de parler...", "Je vous écoute en Dioula. Parlez librement...");
    this.startLiveListening();
  }

  closeLiveMode() {
    this.isLiveMode = false;
    this.isLivePaused = false;
    this.stopLiveVad();
    this.stopLiveMedia();
    if (this.liveAudioCtx && this.liveAudioCtx.state !== "closed") {
      this.liveAudioCtx.close().catch(() => {});
      this.liveAudioCtx = null;
    }
    if (this.liveCurrentAudio) {
      try { this.liveCurrentAudio.pause(); } catch (e) {}
      this.liveCurrentAudio = null;
    }
    if (window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    if (this.modalLiveMode) {
      this.modalLiveMode.classList.remove("open");
      this.modalLiveMode.classList.add("hidden");
    }
  }

  syncLiveLangDisplay() {
    const mode = this.liveVoiceMode || "dyu->fr";
    const [src, tgt] = mode.split("->");
    if (this.liveLangBadgeSrc) {
      this.liveLangBadgeSrc.textContent = src === "dyu" ? "🗣️ Dioula" : "🇫🇷 Français";
    }
    if (this.liveLangBadgeTgt) {
      this.liveLangBadgeTgt.textContent = tgt === "dyu" ? "🗣️ Dioula" : "🇫🇷 Français";
    }
    const userLangLbl = document.getElementById("live-user-lang-lbl");
    const botLangLbl = document.getElementById("live-bot-lang-lbl");
    if (userLangLbl) userLangLbl.textContent = src === "dyu" ? "Dioula" : "Français";
    if (botLangLbl) botLangLbl.textContent = tgt === "dyu" ? "Dioula" : "Français";
  }

  toggleLiveLang() {
    // Uniquement Français <-> Dioula (dyu->fr et fr->dyu)
    const modes = ["dyu->fr", "fr->dyu"];
    const current = this.liveVoiceMode || "dyu->fr";
    const nextIdx = (modes.indexOf(current) + 1) % modes.length;
    this.liveVoiceMode = modes[nextIdx];
    this.syncLiveLangDisplay();
    const [src, tgt] = this.liveVoiceMode.split("->");
    const srcName = src === "dyu" ? "Dioula 🗣️" : "Français 🇫🇷";
    const tgtName = tgt === "dyu" ? "Dioula 🗣️" : "Français 🇫🇷";
    this.showToast(`Mode Live : Vous en ${srcName} ➔ Kouman en ${tgtName}`);
    if (this.isLiveMode && !this.isLivePaused) {
      this.stopLiveMedia();
      this.startLiveListening();
    }
  }

  handleLiveOrbAction() {
    if (!this.isLiveMode) return;
    // Barge-in façon Gemini Live : si Kouman parle, on l'interrompt et on réécoute tout de suite
    if (this.liveCurrentAudio || window.speechSynthesis?.speaking) {
      if (this.liveCurrentAudio) {
        try { this.liveCurrentAudio.pause(); } catch { }
        this.liveCurrentAudio = null;
      }
      if (window.speechSynthesis) {
        window.speechSynthesis.cancel();
      }
      this.isLivePaused = false;
      this.startLiveListening();
      return;
    }
    this.stopAndSendLive();
  }

  setLiveState(state, pillText, hintText) {
    if (!this.liveOrb) return;
    this.liveOrb.className = `relative w-40 h-40 sm:w-44 sm:h-44 rounded-full bg-gradient-to-b from-slate-900 to-slate-950 border border-white/15 flex items-center justify-center transition-all duration-300 cursor-pointer active:scale-95 state-${state}`;
    if (this.liveStatusText) this.liveStatusText.textContent = pillText;
    if (this.liveHintText && hintText) this.liveHintText.textContent = hintText;

    const glow = document.getElementById("live-ambient-glow");
    const ring = document.getElementById("live-ring-spin");
    if (this.liveStatusPill) {
      if (state === "listening") {
        this.liveStatusPill.className = "inline-flex items-center gap-2 px-3.5 py-1 rounded-full text-xs font-bold tracking-wide uppercase bg-cyan-500/15 text-cyan-300 border border-cyan-400/30";
        if (glow) glow.className = "pointer-events-none absolute -bottom-32 left-1/2 -translate-x-1/2 w-[560px] h-[380px] rounded-full bg-gradient-to-t from-blue-600/35 via-cyan-400/20 to-transparent blur-3xl transition-all duration-700";
        if (ring) ring.className = "absolute -inset-1.5 rounded-full bg-gradient-to-r from-blue-500 via-cyan-400 to-indigo-500 opacity-75 blur-[4px] animate-spin";
      } else if (state === "thinking") {
        this.liveStatusPill.className = "inline-flex items-center gap-2 px-3.5 py-1 rounded-full text-xs font-bold tracking-wide uppercase bg-violet-500/20 text-violet-300 border border-violet-400/30";
        if (glow) glow.className = "pointer-events-none absolute -bottom-32 left-1/2 -translate-x-1/2 w-[560px] h-[380px] rounded-full bg-gradient-to-t from-violet-600/35 via-amber-400/20 to-transparent blur-3xl transition-all duration-700";
        if (ring) ring.className = "absolute -inset-1.5 rounded-full bg-gradient-to-r from-violet-500 via-fuchsia-400 to-amber-400 opacity-85 blur-[4px] animate-spin";
      } else if (state === "speaking") {
        this.liveStatusPill.className = "inline-flex items-center gap-2 px-3.5 py-1 rounded-full text-xs font-bold tracking-wide uppercase bg-amber-500/20 text-amber-300 border border-amber-400/30";
        if (glow) glow.className = "pointer-events-none absolute -bottom-32 left-1/2 -translate-x-1/2 w-[560px] h-[380px] rounded-full bg-gradient-to-t from-orange-500/35 via-amber-400/25 to-transparent blur-3xl transition-all duration-700";
        if (ring) ring.className = "absolute -inset-1.5 rounded-full bg-gradient-to-r from-orange-500 via-amber-400 to-rose-400 opacity-85 blur-[4px] animate-spin";
      } else if (state === "paused") {
        this.liveStatusPill.className = "inline-flex items-center gap-2 px-3.5 py-1 rounded-full text-xs font-bold tracking-wide uppercase bg-slate-500/20 text-slate-300 border border-slate-500/30";
      }
    }
  }

  async startLiveListening() {
    if (!this.isLiveMode || this.isLivePaused || this.liveListeningStarting) return;
    if (this.liveMediaRecorder?.state === "recording") return;
    this.liveListeningStarting = true;

    this.setLiveState("listening", "À vous de parler...", "Je vous écoute. Dès que vous vous arrêtez, je réponds.");
    this.liveHasSpoken = false;
    this.liveSpeechCandidateStart = 0;
    this.liveSilenceStartTime = 0;
    this.liveSpeechStartTime = 0;
    this.liveAudioChunks = [];

    try {
      if (!this.liveStream || !this.liveStream.active) {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: {
            channelCount: 1,
            sampleRate: { ideal: 16000 },
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
        });
        if (!this.isLiveMode || this.isLivePaused) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }
        this.liveStream = stream;
      }

      if (!this.liveAudioCtx || this.liveAudioCtx.state === "closed") {
        this.liveAudioCtx = new (window.AudioContext || window.webkitAudioContext)();
      }
      if (this.liveAudioCtx.state === "suspended") {
        await this.liveAudioCtx.resume();
      }
      if (!this.isLiveMode || this.isLivePaused) {
        this.stopLiveMedia();
        return;
      }

      if (this.liveAudioSource) {
        try { this.liveAudioSource.disconnect(); } catch (e) { }
      }
      const source = this.liveAudioCtx.createMediaStreamSource(this.liveStream);
      this.liveAudioSource = source;
      this.liveAnalyser = this.liveAudioCtx.createAnalyser();
      this.liveAnalyser.fftSize = 1024;
      this.liveAnalyser.smoothingTimeConstant = 0.25;
      source.connect(this.liveAnalyser);
      this.liveVadData = new Uint8Array(this.liveAnalyser.frequencyBinCount);
      this.liveVadTimeData = new Uint8Array(this.liveAnalyser.fftSize);

      const recorderOptions = {};
      let chosenMime = "";
      if (typeof MediaRecorder.isTypeSupported === "function") {
        const candidates = [
          "audio/webm;codecs=opus",
          "audio/webm",
          "audio/mp4",
          "audio/aac",
          "audio/ogg;codecs=opus"
        ];
        for (const cand of candidates) {
          if (MediaRecorder.isTypeSupported(cand)) {
            chosenMime = cand;
            break;
          }
        }
      }
      if (chosenMime) {
        recorderOptions.mimeType = chosenMime;
      }
      const recorder = new MediaRecorder(this.liveStream, recorderOptions);
      this.liveMediaRecorder = recorder;
      this.liveAudioChunks = [];
      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) this.liveAudioChunks.push(e.data);
      };

      recorder.onstop = () => {
        const chunks = this.liveAudioChunks.slice();
        this.liveAudioChunks = [];
        if (recorder._discardOnStop || !this.isLiveMode || chunks.length === 0) return;
        const mimeType = recorder.mimeType || chosenMime || "audio/webm";
        const blob = new Blob(chunks, { type: mimeType });
        this.processLiveVoiceMessage(blob);
      };

      // Démarrage propre sans timeslice pour éviter de fragmenter les conteneurs MP4/WebM
      recorder.start();
      this.startLiveVad();
    } catch (err) {
      console.error("Erreur ouverture micro Live:", err);
      if (this.isLiveMode && !this.isLivePaused) {
        this.setLiveState("paused", "Micro inaccessible", "Veuillez autoriser l'accès au micro dans le navigateur.");
      }
    } finally {
      this.liveListeningStarting = false;
    }
  }

  startLiveVad() {
    this.stopLiveVad();
    const bars = document.querySelectorAll("#live-wave-bars .live-bar");

    this.liveVadInterval = setInterval(() => {
      if (!this.liveAnalyser || !this.liveVadTimeData || !this.isLiveMode || this.isLivePaused) return;

      this.liveAnalyser.getByteFrequencyData(this.liveVadData);
      const spectrumAvg = this.liveVadData.reduce((a, b) => a + b, 0) / this.liveVadData.length;
      this.liveAnalyser.getByteTimeDomainData(this.liveVadTimeData);
      let squaredTotal = 0;
      for (let i = 0; i < this.liveVadTimeData.length; i++) {
        const sample = (this.liveVadTimeData[i] - 128) / 128;
        squaredTotal += sample * sample;
      }
      const rms = Math.sqrt(squaredTotal / this.liveVadTimeData.length) * 128;
      const now = Date.now();

      // Animer les barres de spectre
      if (bars && bars.length) {
        bars.forEach((bar, idx) => {
          const sample = this.liveVadData[idx * 3] || spectrumAvg;
          const h = Math.max(4, Math.min(48, (sample / 128) * 36));
          bar.style.height = `${h}px`;
        });
      }

      // Estimer doucement le bruit ambiant avant la parole, puis utiliser une marge
      // différente pour début/fin de phrase afin d'éviter les coupures sur les pauses.
      if (!this.liveHasSpoken && rms < Math.max(8, this.liveNoiseFloor * 2.2)) {
        const ambient = Math.min(rms, 6);
        this.liveNoiseFloor = this.liveNoiseFloor * 0.94 + ambient * 0.06;
      }
      const speechThreshold = Math.max(6, this.liveNoiseFloor * 1.8);
      const silenceThreshold = Math.max(3.5, this.liveNoiseFloor * 1.2);
      const SPEECH_START_MS = 180;
      const SILENCE_MS = 1500;
      const MIN_SPEECH_MS = 500;

      if (!this.liveHasSpoken) {
        if (rms >= speechThreshold) {
          if (!this.liveSpeechCandidateStart) this.liveSpeechCandidateStart = now;
          if (now - this.liveSpeechCandidateStart >= SPEECH_START_MS) {
            this.liveHasSpoken = true;
            this.liveSpeechStartTime = this.liveSpeechCandidateStart;
            const pillText = document.getElementById("live-status-text");
            if (pillText) pillText.textContent = "Je vous écoute...";
          }
        } else {
          this.liveSpeechCandidateStart = 0;
        }
      } else if (rms > silenceThreshold) {
        this.liveSilenceStartTime = 0;
      } else {
        const speechDuration = now - this.liveSpeechStartTime;
        if (speechDuration >= MIN_SPEECH_MS) {
          if (!this.liveSilenceStartTime) {
            this.liveSilenceStartTime = now;
          } else if (now - this.liveSilenceStartTime >= SILENCE_MS) {
            this.stopLiveVad();
            this.stopAndSendLive();
          }
        }
      }
    }, 50);
  }

  stopLiveVad() {
    if (this.liveVadInterval) {
      clearInterval(this.liveVadInterval);
      this.liveVadInterval = null;
    }
    const bars = document.querySelectorAll("#live-wave-bars .live-bar");
    bars.forEach((b) => (b.style.height = "6px"));
  }

  stopLiveMedia() {
    if (this.liveMediaRecorder && this.liveMediaRecorder.state !== "inactive") {
      // Pause, fermeture ou changement de langue : ces fragments ne sont pas une prise complète.
      this.liveMediaRecorder._discardOnStop = true;
      try { this.liveMediaRecorder.stop(); } catch (e) {}
    }
    if (this.liveAudioSource) {
      try { this.liveAudioSource.disconnect(); } catch (e) { }
      this.liveAudioSource = null;
    }
    this.liveAnalyser = null;
    this.liveVadData = null;
    this.liveVadTimeData = null;
    if (this.liveStream) {
      try { this.liveStream.getTracks().forEach((t) => t.stop()); } catch (e) {}
      this.liveStream = null;
    }
  }

  stopAndSendLive() {
    if (this.liveMediaRecorder && this.liveMediaRecorder.state !== "inactive") {
      this.stopLiveVad();
      this.setLiveState("thinking", "Kouman réfléchit...", "Transcription vocale et formulation de la réponse...");
      try {
        this.liveMediaRecorder.stop();
      } catch (e) {
        console.warn("Erreur stop MediaRecorder Live:", e);
      }
    }
  }

  async processLiveVoiceMessage(audioBlob) {
    if (!this.isLiveMode) return;

    // Si le blob audio est trop court ou vide (moins de 1 Ko), c'est un micro-bruit ou clic accidentel
    if (!audioBlob || audioBlob.size < 1000) {
      console.warn("Audio Live trop court ou vide (" + (audioBlob ? audioBlob.size : 0) + " octets)");
      setTimeout(() => {
        if (this.isLiveMode && !this.isLivePaused) this.startLiveListening();
      }, 400);
      return;
    }

    this.setLiveState("thinking", "Kouman réfléchit...", "Analyse et traitement de votre voix...");

    const mode = this.liveVoiceMode || "dyu->fr";
    const [lang, tgt_lang] = mode.split("->");
    const rate = parseFloat(this.selectRate?.value) || 1.0;

    const mime = (audioBlob.type || "").toLowerCase();
    let ext = "webm";
    if (mime.includes("mp4") || mime.includes("m4a") || mime.includes("aac")) {
      ext = "m4a";
    } else if (mime.includes("wav")) {
      ext = "wav";
    } else if (mime.includes("ogg")) {
      ext = "ogg";
    }

    const formData = new FormData();
    formData.append("session_id", this.currentSessionId);
    formData.append("lang", lang);
    formData.append("tgt_lang", tgt_lang);
    formData.append("speaking_rate", rate);
    formData.append("live", "true");
    formData.append("file", audioBlob, `enregistrement_live.${ext}`);

    try {
      const response = await fetch(`${this.apiUrl}/api/v1/chat/voice?debug=true`, {
        method: "POST",
        headers: this.getHeaders(),
        body: formData,
      });

      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        const error = new Error(err.error?.message || `Erreur serveur (${response.status})`);
        error.code = err.error?.code;
        throw error;
      }

      const data = await response.json();
      const transcript = String(data.user_transcript || "").trim();
      if (!/[\p{L}\p{N}]/u.test(transcript)) {
        this.setLiveState("listening", "Je n'ai pas entendu de phrase", "Parlez un peu plus près du micro, puis laissez une courte pause.");
        setTimeout(() => {
          if (this.isLiveMode && !this.isLivePaused) this.startLiveListening();
        }, 500);
        return;
      }
      if (data.token_balance !== undefined && data.token_balance !== null) {
        this.updateTokenBadge(data.token_balance);
      }
      if (!this.isLiveMode) return;

      // Afficher la transcription utilisateur
      const userBox = document.getElementById("live-user-box");
      const userTxt = document.getElementById("live-user-text");
      const userTime = document.getElementById("live-user-time");
      if (userBox && userTxt) {
        userTxt.textContent = `« ${transcript} »`;
        if (userTime) userTime.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        userBox.classList.remove("hidden");
      }

      // Afficher la réponse de Kouman
      const botBox = document.getElementById("live-bot-box");
      const botTxt = document.getElementById("live-bot-text");
      const botTime = document.getElementById("live-bot-time");
      if (botBox && botTxt) {
        botTxt.textContent = `« ${data.reply_text} »`;
        if (botTime) botTime.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        botBox.classList.remove("hidden");
      }

      // Ajouter aussi dans le chat principal en arrière-plan
      this.appendMessage("user", `🎙️ « ${transcript} »`, false, null, true);
      const replyLang = data.reply_lang || tgt_lang;
      if (replyLang !== tgt_lang) {
        this.showToast("La traduction dioula était incomplète. La réponse complète s'affiche en français.", "warning");
      }
      const canPlayAudio = !!data.audio_base64 || replyLang === "dyu";
      this.appendMessage("bot", data.reply_text, canPlayAudio, data.audio_base64, true);

      // Jouer la réponse vocale
      this.setLiveState("speaking", "Kouman parle...", "Kouman vous répond à haute voix.");

      const onAudioFinished = () => {
        if (!this.isLiveMode || this.isLivePaused) return;
        // Pause courte de 250ms pour réactiver le micro mains-libres rapidement
        setTimeout(() => {
          if (this.isLiveMode && !this.isLivePaused) {
            this.startLiveListening();
          }
        }, 250);
      };

      if (data.audio_base64) {
        const audio = new Audio(`data:audio/wav;base64,${data.audio_base64}`);
        audio.playbackRate = rate;
        this.liveCurrentAudio = audio;
        audio.onended = () => {
          this.liveCurrentAudio = null;
          onAudioFinished();
        };
        audio.onerror = () => {
          this.liveCurrentAudio = null;
          onAudioFinished();
        };
        await audio.play().catch((e) => {
          console.warn("Lecture audio Live impossible:", e);
          onAudioFinished();
        });
      } else if (window.speechSynthesis) {
        const utter = new SpeechSynthesisUtterance(data.reply_text);
        utter.lang = replyLang === "fr" ? "fr-FR" : "fr-FR";
        utter.rate = rate;
        utter.onend = onAudioFinished;
        utter.onerror = onAudioFinished;
        window.speechSynthesis.speak(utter);
      } else {
        setTimeout(onAudioFinished, 1500);
      }
    } catch (err) {
      console.error("Erreur cycle Live:", err);
      if (!this.isLiveMode) return;
      if (err.code === "audio_inintelligible" || err.code === "audio_vide") {
        this.setLiveState("listening", "Je n'ai pas compris", "Parlez un peu plus près du micro, puis laissez une courte pause.");
        setTimeout(() => {
          if (this.isLiveMode && !this.isLivePaused) this.startLiveListening();
        }, 500);
        return;
      }
      this.setLiveState("listening", "Je vous écoute...", err.message || "Reparlez dans le micro...");
      this.showToast(`⚠️ ${err.message}`, "warning");
      // Relance de l'écoute après 1.5s
      setTimeout(() => {
        if (this.isLiveMode && !this.isLivePaused) this.startLiveListening();
      }, 1500);
    }
  }

  toggleLivePause() {
    this.isLivePaused = !this.isLivePaused;
    if (this.btnLivePauseLabel) {
      this.btnLivePauseLabel.textContent = this.isLivePaused ? "Reprendre" : "Pause";
    }
    const icon = this.btnLivePause?.querySelector(".material-symbols-outlined");
    if (icon) {
      icon.textContent = this.isLivePaused ? "play_arrow" : "pause";
    }

    if (this.isLivePaused) {
      this.stopLiveVad();
      this.stopLiveMedia();
      if (this.liveCurrentAudio) {
        try { this.liveCurrentAudio.pause(); } catch (e) {}
      }
      if (window.speechSynthesis) {
        window.speechSynthesis.cancel();
      }
      this.setLiveState("paused", "En pause", "Micro mis en pause. Cliquez sur Reprendre pour continuer.");
    } else {
      this.startLiveListening();
    }
  }

  // =====================================================================
  // MESSAGES
  // =====================================================================
  showThinkingIndicator(label = "Kouman réfléchit...") {
    this.hideThinkingIndicator();
    if (!this.messagesContainer) return;
    const row = document.createElement("div");
    row.id = "kouman-thinking-row";
    row.className = "message-row bot";
    row.innerHTML = `
      <div class="msg-avatar">🌍</div>
      <div class="msg-bubble">
        <div class="typing-dots" aria-label="${this.escapeHtml(label)}">
          <span class="typing-dot"></span>
          <span class="typing-dot"></span>
          <span class="typing-dot"></span>
          <span class="typing-label">${this.escapeHtml(label)}</span>
        </div>
      </div>
    `;
    this.messagesContainer.appendChild(row);
    this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
  }

  hideThinkingIndicator() {
    document.getElementById("kouman-thinking-row")?.remove();
  }

  attachImageFile(file) {
    if (!file || !file.type.startsWith("image/")) return;
    if (file.size > 10 * 1024 * 1024) {
      this.showToast("⚠️ Image trop lourde (max 10 Mo)", "warning");
      return;
    }
    this.pendingImageFile = file;
    const reader = new FileReader();
    reader.onload = (ev) => {
      this.pendingImageDataUrl = ev.target?.result || null;
      const box = document.getElementById("chat-image-preview");
      const thumb = document.getElementById("chat-image-thumb");
      const nameEl = document.getElementById("chat-image-name");
      if (thumb && this.pendingImageDataUrl) thumb.src = this.pendingImageDataUrl;
      if (nameEl) nameEl.textContent = file.name || "image.png";
      box?.classList.remove("hidden");
      this.chatInput?.focus();
    };
    reader.readAsDataURL(file);
  }

  clearAttachedImage() {
    this.pendingImageFile = null;
    this.pendingImageDataUrl = null;
    if (this.chatImageInput) this.chatImageInput.value = "";
    document.getElementById("chat-image-preview")?.classList.add("hidden");
  }

  async analyzeAttachedImage(promptText = "") {
    const file = this.pendingImageFile;
    const dataUrl = this.pendingImageDataUrl;
    if (!file) return;

    if (this.welcomeHero) this.welcomeHero.style.display = "none";
    const displayPrompt = promptText || "Analyser cette image";
    this.appendMessage("user", displayPrompt, false, null, false, { imageDataUrl: dataUrl });
    this.chatInput.value = "";
    this.clearAttachedImage();
    this.btnSend.disabled = true;
    this.showThinkingIndicator("Analyse de l'image...");

    const [modeSrc, modeTgt] = (this.currentMode || "fr->dyu").split("->");
    const isDyuInput = /[ɛɔɲŋ]/i.test(displayPrompt);
    const lang = isDyuInput ? "dyu" : (modeSrc || "fr");
    const fd = new FormData();
    fd.append("session_id", this.currentSessionId || "default");
    fd.append("lang", lang);
    fd.append("tgt_lang", modeTgt || lang);
    fd.append("prompt", promptText);
    fd.append("file", file, file.name || "image.png");

    try {
      const res = await fetch(`${this.apiUrl}/api/v1/images/analyze`, {
        method: "POST",
        headers: this.getHeaders(),
        body: fd,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error?.message || "Erreur analyse image");
      this.hideThinkingIndicator();
      if (data.token_balance !== undefined && data.token_balance !== null) {
        this.updateTokenBadge(data.token_balance);
      }
      const canPlayAudio = data.reply_lang === "dyu";
      const { playerEl } = this.appendMessage("bot", data.reply, canPlayAudio, null, true, {
        lang: data.reply_lang,
        frSubtext: data.reply_lang === "dyu" ? data.fr_reply : "",
      });
      if (canPlayAudio && playerEl) setTimeout(() => playerEl.playAudio(true), 120);
    } catch (err) {
      this.hideThinkingIndicator();
      this.appendMessage("bot", `⚠️ ${err.message}`, false, null, false);
    } finally {
      this.btnSend.disabled = false;
    }
  }

  async generateImageFromPrompt(promptText) {
    const prompt = String(promptText || "").trim();
    if (!prompt) return;

    if (this.welcomeHero) this.welcomeHero.style.display = "none";
    this.isImageGenMode = false;
    this.btnGenerateImage?.classList.remove("active-img-mode");
    if (this.chatInput) {
      this.chatInput.value = "";
      this.chatInput.placeholder = "Dioula ou Français...";
    }

    this.appendMessage("user", `🎨 ${prompt}`, false, null, true);
    this.btnSend.disabled = true;
    this.showThinkingIndicator("Création de l'image en cours...");

    const [modeSrc] = (this.currentMode || "fr->dyu").split("->");
    const isDyu = /[ɛɔɲŋ]/i.test(prompt);
    const lang = isDyu ? "dyu" : (modeSrc || "fr");

    try {
      const res = await fetch(`${this.apiUrl}/api/v1/images/generate`, {
        method: "POST",
        headers: this.getHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({
          prompt,
          lang,
          session_id: this.currentSessionId || "default",
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error?.message || "Impossible de générer l'image");
      this.hideThinkingIndicator();
      const dataUrl = `data:${data.mime_type || "image/jpeg"};base64,${data.image_base64}`;
      this.appendMessage("bot", `Image générée pour : « ${data.prompt} »`, false, null, false, {
        lang: "fr",
        imageDataUrl: dataUrl,
        imageAlt: data.en_prompt || data.prompt,
        imageProvider: data.provider || "IA Image",
      });
    } catch (err) {
      this.hideThinkingIndicator();
      this.appendMessage("bot", `⚠️ ${err.message}`, false, null, false);
    } finally {
      this.btnSend.disabled = false;
    }
  }

  formatInlineMarkdown(escapedText) {
    return escapedText
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\*([^*]+)\*/g, "<em>$1</em>");
  }

  formatResponseHtml(rawText) {
    const clean = String(rawText || "").trim();
    if (!clean) return "";

    const lines = clean.replace(/\r\n/g, "\n").split("\n").map((l) => l.trim()).filter(Boolean);
    // Si une seule ligne longue avec plusieurs phrases, aérer en paragraphes lisibles
    const blocks = [];
    if (lines.length === 1 && lines[0].length > 110) {
      const sentences = lines[0].split(/(?<=[.!?…])\s+/).filter(Boolean);
      if (sentences.length > 1) {
        sentences.forEach((s) => blocks.push(`<p>${this.formatInlineMarkdown(this.escapeHtml(s))}</p>`));
        return blocks.join("");
      }
    }

    let listItems = [];
    const flushList = () => {
      if (listItems.length) {
        blocks.push(`<ul>${listItems.join("")}</ul>`);
        listItems = [];
      }
    };

    for (const line of lines) {
      const bulletMatch = line.match(/^(?:[-*•]|\d+[.)])\s+(.*)$/);
      if (bulletMatch) {
        listItems.push(`<li>${this.formatInlineMarkdown(this.escapeHtml(bulletMatch[1]))}</li>`);
      } else {
        flushList();
        blocks.push(`<p>${this.formatInlineMarkdown(this.escapeHtml(line))}</p>`);
      }
    }
    flushList();
    return blocks.join("");
  }

  appendMessage(sender, text, canPlayAudio = false, base64Audio = null, save = true, meta = null) {
    const row = document.createElement("div");
    row.className = `message-row ${sender}`;
    const avatar = document.createElement("div");
    avatar.className = "msg-avatar";
    avatar.textContent = sender === "bot" ? "🌍" : "👤";
    const bubble = document.createElement("div");
    bubble.className = "msg-bubble";

    const isWarningOrErr = sender === "bot" && String(text || "").startsWith("⚠️");
    if (sender === "bot" && !isWarningOrErr) {
      const metaBar = document.createElement("div");
      metaBar.className = "msg-meta-bar";
      const langLabel = meta?.lang === "fr" ? "🇫🇷 Français" : (canPlayAudio || meta?.lang === "dyu" ? "🗣️ Dioula" : "Réponse");
      metaBar.innerHTML = `
        <div class="msg-meta-left">
          <span class="msg-sender-name">Kouman</span>
          <span class="msg-lang-pill">${langLabel}</span>
        </div>
      `;
      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "msg-copy-btn";
      copyBtn.textContent = "Copier";
      copyBtn.addEventListener("click", () => {
        navigator.clipboard?.writeText(text).then(() => {
          copyBtn.textContent = "✓ Copié";
          setTimeout(() => { copyBtn.textContent = "Copier"; }, 1400);
        }).catch(() => {});
      });
      metaBar.appendChild(copyBtn);
      bubble.appendChild(metaBar);
    }

    const textEl = document.createElement("div");
    if (sender === "bot" && !isWarningOrErr) {
      textEl.className = "msg-text msg-formatted";
      textEl.innerHTML = this.formatResponseHtml(text);
    } else {
      textEl.className = "msg-text";
      textEl.textContent = text;
    }
    bubble.appendChild(textEl);

    if (sender === "bot" && meta?.frSubtext && meta.frSubtext.trim() && meta.frSubtext.trim() !== String(text || "").trim()) {
      const subBox = document.createElement("div");
      subBox.className = "msg-translation-sub";
      subBox.innerHTML = `
        <div class="msg-translation-sub-label">🇫🇷 Sens en français</div>
        <div>${this.formatResponseHtml(meta.frSubtext)}</div>
      `;
      bubble.appendChild(subBox);
    }

    if (meta?.imageDataUrl) {
      const wrap = document.createElement("div");
      wrap.className = "msg-image-wrap";
      const img = document.createElement("img");
      img.src = meta.imageDataUrl;
      img.alt = meta.imageAlt || "Image Kouman AI";
      img.addEventListener("click", () => {
        const w = window.open();
        if (w) w.document.write(`<img src="${meta.imageDataUrl}" style="max-width:100%;height:auto;">`);
      });
      wrap.appendChild(img);
      if (sender === "bot") {
        const footer = document.createElement("div");
        footer.className = "msg-image-footer";
        footer.innerHTML = `<span>${this.escapeHtml(meta.imageProvider || "Kouman Vision/Art")}</span>`;
        const dl = document.createElement("a");
        dl.className = "msg-image-dl";
        dl.href = meta.imageDataUrl;
        dl.download = `kouman_image_${Date.now()}.png`;
        dl.textContent = "Télécharger";
        footer.appendChild(dl);
        wrap.appendChild(footer);
      }
      bubble.appendChild(wrap);
    }

    let playerEl = null;
    if (canPlayAudio) {
      playerEl = this.createAudioPlayer(text, base64Audio);
      bubble.appendChild(playerEl);
    }
    row.appendChild(avatar);
    row.appendChild(bubble);
    this.messagesContainer.appendChild(row);
    this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;

    // Sauvegarde persistante dans l'historique de la session
    if (save && this.currentSessionId && this.profileId) {
      const msgObj = {
        sender,
        text,
        canPlayAudio: !!canPlayAudio,
        meta: meta || undefined,
        timestamp: Date.now()
      };
      addMessageToSession(this.profileId, this.currentSessionId, msgObj);
      if (this.currentSession) {
        if (!this.currentSession.messages) this.currentSession.messages = [];
        this.currentSession.messages.push(msgObj);
        this.currentSession.updatedAt = Date.now();
        this.currentSession.messageCount = this.currentSession.messages.length;
      }
      this.syncSessionToServer(this.currentSession);
      this.renderSidebar();
    }
    return { row, playerEl };
  }

  /**
   * Lecteur audio interactif avec contrôle de vitesse en direct (playbackRate) et méthode .playAudio().
   */
  createAudioPlayer(text, base64Audio = null) {
    const player = document.createElement("div");
    player.className = "msg-audio-player";
    let currentBase64 = base64Audio;
    let audioElement = null;
    let isPlaying = false;
    let currentSpeed = parseFloat(this.selectRate?.value) || 1.0;
    const speeds = [0.75, 0.9, 1.0, 1.25, 1.5];

    const playBtn = document.createElement("button");
    playBtn.className = "player-play-btn";
    playBtn.innerHTML = `<span class="icon">▶</span> <span class="label">Écouter</span>`;

    const progressTrack = document.createElement("div");
    progressTrack.className = "player-progress-track";
    const progressBar = document.createElement("div");
    progressBar.className = "player-progress-bar";
    progressTrack.appendChild(progressBar);

    const timeLabel = document.createElement("span");
    timeLabel.className = "player-time-label";
    timeLabel.textContent = "0:00";

    const speedBtn = document.createElement("button");
    speedBtn.className = "player-speed-btn";
    speedBtn.title = "Cliquer pour modifier la vitesse";
    speedBtn.innerHTML = `<span>⚡</span> <strong>${currentSpeed}x</strong>`;
    speedBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const idx = speeds.indexOf(currentSpeed);
      currentSpeed = speeds[(idx + 1) % speeds.length];
      speedBtn.querySelector("strong").textContent = `${currentSpeed}x`;
      if (audioElement) { audioElement.playbackRate = currentSpeed; audioElement.preservesPitch = true; }
      this.showToast(`Vitesse : ${currentSpeed}x`);
    });

    const updatePlayState = (playing) => {
      isPlaying = playing;
      if (playing) {
        playBtn.classList.add("playing");
        playBtn.querySelector(".icon").textContent = "⏸";
        playBtn.querySelector(".label").textContent = "Pause";
      } else {
        playBtn.classList.remove("playing");
        playBtn.querySelector(".icon").textContent = "▶";
        playBtn.querySelector(".label").textContent = "Écouter";
      }
    };

    const startAudioPlayback = async (isAutoplay = false) => {
      if (isPlaying && audioElement) {
        audioElement.pause();
        updatePlayState(false);
        return;
      }
      if (!currentBase64) {
        playBtn.disabled = true;
        playBtn.querySelector(".label").textContent = "Génération...";
        try {
          const res = await fetch(`${this.apiUrl}/api/v1/audio/synthesize`, {
            method: "POST",
            headers: this.getHeaders({ "Content-Type": "application/json" }),
            body: JSON.stringify({ text, lang: "dyu", speaking_rate: currentSpeed, fast_mode: isAutoplay }),
          });
          if (!res.ok) throw new Error("Erreur TTS");
          const data = await res.json();
          currentBase64 = data.audio_base64;
          if (this.stepTtsText) this.stepTtsText.textContent = `Audio prêt (${Math.round(data.time_ms || 0)} ms de synthèse).`;
          if (this.statTtsMs) this.statTtsMs.textContent = `${Math.round(data.time_ms || 0)} ms`;
        } catch {
          playBtn.disabled = false;
          playBtn.querySelector(".label").textContent = "Écouter";
          return;
        }
        playBtn.disabled = false;
      }

      if (this.activeAudio && this.activeAudio !== audioElement) {
        try { this.activeAudio.pause(); } catch { }
        if (this.activeAudio._onStopCallback) this.activeAudio._onStopCallback();
      }

      if (!audioElement) {
        audioElement = new Audio(`data:audio/wav;base64,${currentBase64}`);
        audioElement.preservesPitch = true;
        audioElement.playbackRate = currentSpeed;
        audioElement.addEventListener("timeupdate", () => {
          if (audioElement.duration) {
            progressBar.style.width = `${(audioElement.currentTime / audioElement.duration) * 100}%`;
            const fmt = (s) => `${Math.floor(s / 60)}:${Math.floor(s % 60).toString().padStart(2, "0")}`;
            timeLabel.textContent = `${fmt(audioElement.currentTime)} / ${fmt(audioElement.duration)}`;
          }
        });
        audioElement.addEventListener("ended", () => {
          updatePlayState(false);
          progressBar.style.width = "0%";
          timeLabel.textContent = "0:00";
        });
        audioElement._onStopCallback = () => updatePlayState(false);
      } else {
        audioElement.playbackRate = currentSpeed;
      }

      this.activeAudio = audioElement;
      try {
        await audioElement.play();
        updatePlayState(true);
      } catch (err) {
        console.warn("Autoplay audio bloqué ou reporté:", err);
        updatePlayState(false);
        // Animation douce invitant l'utilisateur à écouter
        playBtn.classList.add("animate-pulse");
        setTimeout(() => playBtn.classList.remove("animate-pulse"), 4000);
      }
    };

    player.playAudio = startAudioPlayback;
    playBtn.addEventListener("click", () => startAudioPlayback(false));

    player.appendChild(playBtn);
    player.appendChild(progressTrack);
    player.appendChild(timeLabel);
    player.appendChild(speedBtn);
    return player;
  }

  // =====================================================================
  // INSPECTOR
  // =====================================================================
  updateInspectorFromDebug(debug, totalMs, lang = "dyu", userText = "", botReply = "") {
    if (this.inspectorStatusBadge) {
      this.inspectorStatusBadge.className = "inspector-badge done";
      this.inspectorStatusBadge.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-current"></span><span>Terminé (${totalMs} ms)</span>`;
    }
    if (this.statTotalMs) this.statTotalMs.textContent = `${totalMs} ms`;

    // Étape 1 : Saisie / STT
    if (this.stepSttText) {
      this.stepSttText.textContent = userText ? `« ${userText} »` : "Saisie texte direct";
    }
    if (this.statSttMs) this.statSttMs.textContent = "0 ms";
    if (this.stepSttModel) this.stepSttModel.textContent = "Clavier / Saisie directe";

    // Étape 2 : MT In (vers français)
    const t = debug?.timings_ms || {};
    if (lang === "fr") {
      if (this.stepMtInText) this.stepMtInText.textContent = userText ? `« ${userText} » (Langue pivot directe)` : "Message reçu directement en français (pivot).";
      if (this.statMtInMs) this.statMtInMs.textContent = "0 ms";
    } else {
      if (this.stepMtInText) this.stepMtInText.textContent = debug?.fr_input ? `« ${debug.fr_input} »` : "Traduction en français effectuée.";
      if (this.statMtInMs) this.statMtInMs.textContent = t.mt_in ? `${Math.round(t.mt_in)} ms` : "0 ms";
    }

    // Étape 3 : LLM
    if (this.stepLlmText) this.stepLlmText.textContent = debug?.fr_reply ? `« ${debug.fr_reply} »` : "Réponse générée par le modèle.";
    if (this.statLlmMs) this.statLlmMs.textContent = t.llm ? `${Math.round(t.llm)} ms` : "— ms";

    // Étape 4 : MT Out (vers dioula)
    if (botReply) {
      if (this.stepMtOutText) this.stepMtOutText.textContent = `« ${botReply} »`;
    } else {
      if (this.stepMtOutText) this.stepMtOutText.textContent = "Traduction Dioula générée.";
    }
    if (this.statMtOutMs) this.statMtOutMs.textContent = t.mt_out ? `${Math.round(t.mt_out)} ms` : "0 ms";

    // Étape 5 : la synthèse est déclenchée dans le navigateur après la réponse du chat.
    if (this.stepTtsText) {
      if (botReply && lang !== "fr") {
        this.stepTtsText.textContent = "Lecture automatique : synthèse vocale en cours…";
        if (this.statTtsMs) this.statTtsMs.textContent = "En cours";
      } else {
        this.stepTtsText.textContent = "Mode texte pur (Pas de synthèse audio demandée).";
        if (this.statTtsMs) this.statTtsMs.textContent = "0 ms";
      }
    }
  }

  updateInspectorFromVoice(data, totalMs) {
    if (this.inspectorStatusBadge) {
      this.inspectorStatusBadge.className = "inspector-badge done";
      this.inspectorStatusBadge.innerHTML = `<span class="w-1.5 h-1.5 rounded-full bg-current"></span><span>Terminé (Vocal - ${totalMs} ms)</span>`;
    }
    if (this.statTotalMs) this.statTotalMs.textContent = `${totalMs} ms`;

    const t = data.timings_ms || {};

    // Étape 1 : STT
    if (this.stepSttText) this.stepSttText.textContent = data.user_transcript ? `« ${data.user_transcript} »` : "Audio transcrit avec succès.";
    if (this.statSttMs) this.statSttMs.textContent = t.stt ? `${Math.round(t.stt)} ms` : "— ms";
    if (this.stepSttModel) {
      this.stepSttModel.textContent = data.lang === "fr"
        ? "openai/whisper-base (Whisper)"
        : "MALIBA-AI/bambara-asr-v3 (Whisper)";
    }

    // Étape 2 : MT In
    if (this.stepMtInText) {
      if (data.debug?.fr_input) {
        this.stepMtInText.textContent = `« ${data.debug.fr_input} »`;
      } else if (data.lang === "fr") {
        this.stepMtInText.textContent = data.user_transcript ? `« ${data.user_transcript} » (Langue pivot)` : "Audio capté en français.";
      } else {
        this.stepMtInText.textContent = "Traduction vers pivot effectuée.";
      }
    }
    if (this.statMtInMs) this.statMtInMs.textContent = t.mt_in ? `${Math.round(t.mt_in)} ms` : "0 ms";

    // Étape 3 : LLM
    if (this.stepLlmText) this.stepLlmText.textContent = data.debug?.fr_reply ? `« ${data.debug.fr_reply} »` : "Réponse générée par le modèle.";
    if (this.statLlmMs) this.statLlmMs.textContent = t.llm ? `${Math.round(t.llm)} ms` : "— ms";

    // Étape 4 : MT Out
    if (this.stepMtOutText) this.stepMtOutText.textContent = data.reply_text ? `« ${data.reply_text} »` : "Traduction Dioula finale.";
    if (this.statMtOutMs) this.statMtOutMs.textContent = t.mt_out ? `${Math.round(t.mt_out)} ms` : "0 ms";

    // Étape 5 : TTS
    if (this.stepTtsText) {
      this.stepTtsText.textContent = data.audio_base64
        ? "Audio synthétisé via Spark-TTS Bambara (Bourama - 24kHz)."
        : "Synthèse vocale terminée.";
    }
    if (this.statTtsMs) this.statTtsMs.textContent = t.tts ? `${Math.round(t.tts)} ms` : "0 ms";
  }

  // =====================================================================
  // TTS / AUDIO
  // =====================================================================
  async playTTS(text, rate = 1.0) {
    try {
      this.showToast("Génération de la voix dioula...");
      const res = await fetch(`${this.apiUrl}/api/v1/audio/synthesize`, {
        method: "POST",
        headers: this.getHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ text, lang: "dyu", speaking_rate: rate }),
      });
      if (!res.ok) throw new Error();
      const data = await res.json();
      this.playBase64Audio(data.audio_base64);
    } catch { console.warn("TTS échoué"); }
  }

  playBase64Audio(base64String) {
    if (this.activeAudio) this.activeAudio.pause();
    const audio = new Audio(`data:audio/wav;base64,${base64String}`);
    this.activeAudio = audio;
    audio.play().catch(e => console.log("Lecture bloquée:", e));
  }

  speakFrench(text, rate = 1.0) {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = "fr-FR";
      utter.rate = rate;
      window.speechSynthesis.speak(utter);
    }
  }

  playTranslationAudio(text, lang = "dyu", rate = 1.0) {
    if (!text) return;
    if (lang === "dyu") {
      this.playTTS(text, rate);
    } else {
      this.speakFrench(text, rate);
    }
  }

  // =====================================================================
  // TRADUCTEUR DIRECT & VOCAL BIDIRECTIONNEL
  // =====================================================================
  async toggleTranslateVoiceRecording() {
    if (this.isRecordingTranslate) {
      this.stopTranslateVoiceRecording();
    } else {
      await this.startTranslateVoiceRecording();
    }
  }

  async startTranslateVoiceRecording() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          sampleRate: 16000,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        }
      });
      const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
        ? "audio/webm;codecs=opus"
        : (MediaRecorder.isTypeSupported("audio/mp4") ? "audio/mp4" : "");
      this.translateMediaRecorder = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
      this.translateAudioChunks = [];

      this.translateMediaRecorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) this.translateAudioChunks.push(e.data);
      };

      this.translateMediaRecorder.onstop = async () => {
        stream.getTracks().forEach(t => t.stop());
        const blob = new Blob(this.translateAudioChunks, {
          type: this.translateMediaRecorder.mimeType || "audio/wav"
        });
        await this.processTranslateVoiceAudio(blob);
      };

      this.translateMediaRecorder.start(250);
      this.isRecordingTranslate = true;

      // État UI pendant l'enregistrement
      if (this.btnRecordTranslateVoice) {
        this.btnRecordTranslateVoice.classList.remove("bg-primary");
        this.btnRecordTranslateVoice.classList.add("bg-error", "animate-pulse");
      }
      if (this.translateMicIcon) this.translateMicIcon.textContent = "stop";
      if (this.translateMicLabel) this.translateMicLabel.textContent = "Arrêter";
      if (this.translateMicStatus) {
        const srcLabel = this.selectSrcLang?.value === "dyu" ? "Dioula" : "Français";
        this.translateMicStatus.textContent = `🎙️ Écoute (${srcLabel})... Cliquez pour traduire`;
        this.translateMicStatus.classList.remove("hidden");
      }
      this.showToast("🎙️ Parlez maintenant...");
    } catch (err) {
      console.error("Micro indisponible:", err);
      this.showToast("⚠️ Impossible d'accéder au microphone.");
    }
  }

  stopTranslateVoiceRecording() {
    if (!this.translateMediaRecorder || !this.isRecordingTranslate) return;
    this.isRecordingTranslate = false;
    if (this.translateMediaRecorder.state !== "inactive") {
      this.translateMediaRecorder.stop();
    }
    // Rétablir UI
    if (this.btnRecordTranslateVoice) {
      this.btnRecordTranslateVoice.classList.remove("bg-error", "animate-pulse");
      this.btnRecordTranslateVoice.classList.add("bg-primary");
    }
    if (this.translateMicIcon) this.translateMicIcon.textContent = "mic";
    if (this.translateMicLabel) this.translateMicLabel.textContent = "Parler";
    if (this.translateMicStatus) {
      this.translateMicStatus.textContent = "Transcription vocale...";
    }
  }

  async processTranslateVoiceAudio(audioBlob) {
    if (!audioBlob || audioBlob.size < 100) {
      if (this.translateMicStatus) this.translateMicStatus.classList.add("hidden");
      this.showToast("Audio vide");
      return;
    }
    const src = this.selectSrcLang?.value || "fr";
    const ext = audioBlob.type.includes("webm") ? "webm" : (audioBlob.type.includes("mp4") ? "mp4" : "wav");
    const formData = new FormData();
    formData.append("file", audioBlob, `vocal_translate.${ext}`);

    if (this.translateSrcText) this.translateSrcText.value = "Transcription vocale en cours...";
    if (this.translateTgtText) this.translateTgtText.value = "En attente...";

    try {
      const res = await fetch(`${this.apiUrl}/api/v1/audio/transcribe?lang=${src}`, {
        method: "POST",
        headers: this.getHeaders(),
        body: formData,
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error?.message || `Erreur transcription (${res.status})`);
      }
      const data = await res.json();
      const transcribedText = (data.text || "").trim();
      if (!transcribedText) {
        throw new Error("Aucune parole détectée.");
      }
      if (this.translateSrcText) this.translateSrcText.value = transcribedText;
      if (this.translateMicStatus) this.translateMicStatus.classList.add("hidden");

      // Traduction automatique avec lecture audio (autoPlay=true)
      await this.runDirectTranslate(true);
    } catch (e) {
      if (this.translateSrcText) this.translateSrcText.value = "";
      if (this.translateTgtText) this.translateTgtText.value = `⚠️ ${e.message}`;
      if (this.translateMicStatus) this.translateMicStatus.classList.add("hidden");
      this.showToast(`⚠️ ${e.message}`);
    }
  }

  async runDirectTranslate(autoPlay = false) {
    const text = this.translateSrcText.value.trim();
    if (!text) return;
    const src = this.selectSrcLang.value;
    const tgt = this.selectTgtLang.value;
    this.translateTgtText.value = "Traduction en cours...";
    const t0 = performance.now();
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/translate`, {
        method: "POST",
        headers: this.getHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ text, src, tgt }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error?.message || "Erreur de traduction");
      }
      const data = await res.json();
      const elapsed = Math.round(performance.now() - t0);
      this.translateTgtText.value = data.translation;
      this.translateTimeIndicator.textContent = `Délai NLLB : ${data.time_ms || elapsed} ms`;

      // Lecture vocale automatique de la traduction si demandée
      if (autoPlay && data.translation) {
        const rate = parseFloat(this.btnDirectTtsSpeed?.textContent) || 1.0;
        this.playTranslationAudio(data.translation, tgt, rate);
      }
    } catch (e) {
      this.translateTgtText.value = `⚠️ ${e.message}`;
    }
  }

  swapLanguages() {
    const tmpLang = this.selectSrcLang.value;
    this.selectSrcLang.value = this.selectTgtLang.value;
    this.selectTgtLang.value = tmpLang;
    const tmpText = this.translateSrcText.value;
    this.translateSrcText.value = this.translateTgtText.value;
    this.translateTgtText.value = tmpText;
    if (this.translateSrcText.value) this.runDirectTranslate(false);
  }

  // =====================================================================
  // TOAST
  // =====================================================================
  showToast(msg) {
    let toast = document.getElementById("kouman-toast");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "kouman-toast";
      toast.style.cssText = `
        position: fixed; bottom: 24px; right: 24px; background: rgba(18, 24, 38, 0.95);
        color: #f59e0b; padding: 12px 20px; border-radius: 9999px; font-size: 0.85rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.5); border: 1px solid rgba(245, 158, 11, 0.3);
        z-index: 9999; backdrop-filter: blur(10px); transition: all 0.3s ease;
      `;
      document.body.appendChild(toast);
    }
    toast.textContent = msg;
    toast.style.opacity = "1";
    toast.style.transform = "translateY(0)";
    clearTimeout(this._toastTimeout);
    this._toastTimeout = setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateY(10px)";
    }, 2800);
  }

  // =========================================================================
  // MODE AGENCE ORANGE (GUICHET BILINGUE FR <-> DIOULA + TICKETS)
  // =========================================================================
  toggleAgencyDir() {
    this.agencyMode = this.agencyMode === "dyu->fr" ? "fr->dyu" : "dyu->fr";
    const lbl = document.getElementById("agency-dir-label");
    if (lbl) {
      lbl.textContent =
        this.agencyMode === "dyu->fr"
          ? "🗣️ Client Dioula ➔ 🇫🇷 Conseiller"
          : "🇫🇷 Conseiller ➔ 🗣️ Client Dioula";
    }
  }

  async loadAgencyData() {
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/agency/config`, { headers: this.getHeaders() });
      if (res.ok) {
        const cfg = await res.json();
        const box = document.getElementById("agency-quick-phrases");
        if (box) {
          box.innerHTML = "";
          (cfg.quick_phrases || []).forEach((p) => {
            const btn = document.createElement("button");
            btn.className =
              "px-3 py-1.5 rounded-xl bg-surface-container-lowest hover:bg-orange-50 border border-orange-300/60 text-xs font-semibold text-on-surface transition-all active:scale-95 cursor-pointer flex items-center gap-1.5";
            btn.innerHTML = `<span>🔊</span><span>${this.escapeHtml(p.title)}</span>`;
            btn.title = `${p.fr}\n→ ${p.dyu}`;
            btn.addEventListener("click", () => this.playAgencyQuickPhrase(p));
            box.appendChild(btn);
          });
        }
        const ussd = document.getElementById("agency-ussd-bar");
        if (ussd) {
          ussd.innerHTML = (cfg.ussd_shortcuts || [])
            .map((u) => `<span class="px-2 py-0.5 rounded bg-surface-container-lowest border border-outline-variant/30" title="${this.escapeHtml(u.desc)}">${this.escapeHtml(u.code)}</span>`)
            .join("");
        }
      }
    } catch { }
    this.loadAgencyTickets();
  }

  appendAgencyBubble(who, frText, dyuText, audioB64 = null) {
    const container = document.getElementById("agency-messages");
    if (!container) return;
    if (container.querySelector(".text-center")) container.innerHTML = "";
    const isClient = who === "client";
    const card = document.createElement("div");
    card.className = isClient
      ? "p-3 rounded-2xl bg-surface-container border border-outline-variant/30 self-start max-w-[90%]"
      : "p-3 rounded-2xl bg-orange-50 border border-orange-300/50 self-end max-w-[90%]";
    card.innerHTML = `
      <div class="text-[10px] font-bold uppercase tracking-wider ${isClient ? "text-on-surface-variant" : "text-[#E65100]"} mb-1">
        ${isClient ? "🗣️ Client (Dioula)" : "🏢 Conseiller / Kouman (Orange)"}
      </div>
      ${dyuText ? `<div class="text-sm font-semibold text-on-surface">${this.escapeHtml(dyuText)}</div>` : ""}
      ${frText ? `<div class="text-xs text-on-surface-variant mt-0.5">${this.escapeHtml(frText)}</div>` : ""}
    `;
    container.appendChild(card);
    container.scrollTop = container.scrollHeight;
    if (audioB64) {
      try {
        const audio = new Audio(`data:audio/wav;base64,${audioB64}`);
        audio.play().catch(() => {});
      } catch { }
    }
  }

  async playAgencyQuickPhrase(phrase) {
    this.appendAgencyBubble("conseiller", phrase.fr, phrase.dyu, null);
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/audio/synthesize`, {
        method: "POST",
        headers: this.getHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ text: phrase.dyu, lang: "dyu", speaking_rate: 1.0 }),
      });
      if (res.ok) {
        const data = await res.json();
        if (data.audio_base64) {
          new Audio(`data:audio/wav;base64,${data.audio_base64}`).play().catch(() => {});
        }
      }
    } catch { }
  }

  showAgencyThinking(label = "Kouman réfléchit...") {
    this.hideAgencyThinking();
    const container = document.getElementById("agency-messages");
    if (!container) return;
    if (container.querySelector(".text-center")) container.innerHTML = "";
    const card = document.createElement("div");
    card.id = "agency-thinking-row";
    card.className = "p-3 rounded-2xl bg-orange-50 border border-orange-300/50 self-end max-w-[90%]";
    card.innerHTML = `
      <div class="typing-dots" aria-label="${this.escapeHtml(label)}">
        <span class="typing-dot" style="background-color:#E65100;"></span>
        <span class="typing-dot" style="background-color:#E65100;"></span>
        <span class="typing-dot" style="background-color:#E65100;"></span>
        <span class="typing-label">${this.escapeHtml(label)}</span>
      </div>
    `;
    container.appendChild(card);
    container.scrollTop = container.scrollHeight;
  }

  hideAgencyThinking() {
    document.getElementById("agency-thinking-row")?.remove();
  }

  async sendAgencyText() {
    const input = document.getElementById("agency-input-text");
    const text = input?.value.trim();
    if (!text) return;
    input.value = "";
    const [src, tgt] = (this.agencyMode || "dyu->fr").split("->");
    this.appendAgencyBubble(src === "dyu" ? "client" : "conseiller", src === "fr" ? text : "", src === "dyu" ? text : "");
    this.showAgencyThinking("Kouman réfléchit...");
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/chat?debug=true`, {
        method: "POST",
        headers: this.getHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({
          session_id: this.agencySessionId,
          lang: src,
          tgt_lang: tgt,
          message: text,
          profile: "orange_agence",
        }),
      });
      if (!res.ok) throw new Error("Erreur serveur");
      const data = await res.json();
      if (data.token_balance !== undefined && data.token_balance !== null) {
        this.updateTokenBadge(data.token_balance);
      }
      const replyFr = data.debug?.fr_reply || (data.lang === "fr" ? data.reply : "");
      const replyDyu = data.lang === "dyu" ? data.reply : "";
      let audioB64 = null;
      if (replyDyu) {
        const ttsRes = await fetch(`${this.apiUrl}/api/v1/audio/synthesize`, {
          method: "POST",
          headers: this.getHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify({ text: replyDyu, lang: "dyu", speaking_rate: 1.0 }),
        });
        if (ttsRes.ok) audioB64 = (await ttsRes.json()).audio_base64;
      }
      this.hideAgencyThinking();
      this.appendAgencyBubble("conseiller", replyFr, replyDyu, audioB64);
    } catch (e) {
      this.hideAgencyThinking();
      this.showToast(`⚠️ ${e.message}`, "warning");
    }
  }

  async toggleAgencyRecord() {
    const btn = document.getElementById("btn-agency-record");
    const icon = document.getElementById("agency-mic-icon");
    if (this.isRecordingAgency && this.agencyRecorder) {
      this.isRecordingAgency = false;
      if (icon) icon.textContent = "mic";
      btn?.classList.remove("animate-pulse");
      try { this.agencyRecorder.stop(); } catch { }
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks = [];
      const rec = new MediaRecorder(stream);
      this.agencyRecorder = rec;
      this.isRecordingAgency = true;
      if (icon) icon.textContent = "stop";
      btn?.classList.add("animate-pulse");
      rec.ondataavailable = (e) => { if (e.data?.size > 0) chunks.push(e.data); };
      rec.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunks, { type: rec.mimeType || "audio/webm" });
        const [src, tgt] = (this.agencyMode || "dyu->fr").split("->");
        const fd = new FormData();
        fd.append("session_id", this.agencySessionId);
        fd.append("lang", src);
        fd.append("tgt_lang", tgt);
        fd.append("profile", "orange_agence");
        fd.append("file", blob, blob.type.includes("mp4") ? "agence.m4a" : "agence.webm");
        this.showAgencyThinking("Kouman écoute et réfléchit...");
        try {
          const res = await fetch(`${this.apiUrl}/api/v1/chat/voice?debug=true`, {
            method: "POST",
            headers: this.getHeaders(),
            body: fd,
          });
          const data = await res.json();
          if (!res.ok) throw new Error(data.error?.message || "Erreur vocale");
          this.hideAgencyThinking();
          this.appendAgencyBubble(
            src === "dyu" ? "client" : "conseiller",
            data.debug?.fr_input || (src === "fr" ? data.user_transcript : ""),
            src === "dyu" ? data.user_transcript : ""
          );
          this.appendAgencyBubble(
            "conseiller",
            data.debug?.fr_reply || (data.reply_lang === "fr" ? data.reply_text : ""),
            data.reply_lang === "dyu" ? data.reply_text : "",
            data.audio_base64
          );
        } catch (err) {
          this.hideAgencyThinking();
          this.showToast(`⚠️ ${err.message}`, "warning");
        }
      };
      rec.start();
    } catch (err) {
      this.showToast("Micro inaccessible : " + err.message, "warning");
    }
  }

  async createAgencyTicket() {
    const category = document.getElementById("select-agency-category")?.value || "orange_money";
    const sumInput = document.getElementById("input-agency-summary");
    const summary = sumInput?.value.trim() || "";
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/agency/tickets`, {
        method: "POST",
        headers: this.getHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({
          session_id: this.agencySessionId,
          category,
          summary_fr: summary,
          auto_summarize: true,
        }),
      });
      if (!res.ok) throw new Error("Impossible d'enregistrer le ticket");
      if (sumInput) sumInput.value = "";
      this.agencySessionId = `agence_${Date.now()}`;
      this.showToast("✅ Ticket d'agence enregistré");
      this.loadAgencyTickets();
    } catch (e) {
      this.showToast(`⚠️ ${e.message}`, "warning");
    }
  }

  async loadAgencyTickets() {
    try {
      const res = await fetch(`${this.apiUrl}/api/v1/agency/tickets`, { headers: this.getHeaders() });
      if (!res.ok) return;
      const data = await res.json();
      const list = document.getElementById("agency-tickets-list");
      if (!list) return;
      list.innerHTML = "";
      const tickets = data.tickets || [];
      if (!tickets.length) {
        list.innerHTML = `<div class="text-on-surface-variant italic">Aucun ticket enregistré.</div>`;
        return;
      }
      tickets.slice(0, 10).forEach((t) => {
        const item = document.createElement("div");
        item.className = "p-2 rounded-xl bg-surface-container-lowest border border-outline-variant/20";
        item.innerHTML = `
          <div class="flex items-center justify-between text-[10px] font-bold text-[#E65100] uppercase">
            <span>#${t.id} • ${this.escapeHtml(t.category)}</span>
            <span class="text-emerald-600">${this.escapeHtml(t.status)}</span>
          </div>
          <div class="text-[11px] text-on-surface mt-0.5 line-clamp-2">${this.escapeHtml(t.summary_fr)}</div>
        `;
        list.appendChild(item);
      });
    } catch { }
  }
}

// ==========================================================================
// DÉMARRAGE
// ==========================================================================
document.addEventListener("DOMContentLoaded", () => {
  // Ajouter l'animation de sortie pour le login
  const style = document.createElement("style");
  style.textContent = `
    @keyframes loginCardOut {
      to { opacity: 0; transform: scale(0.95); }
    }
  `;
  document.head.appendChild(style);

  const openApp = (profileId) => {
    document.getElementById("login-screen").style.display = "none";
    document.getElementById("app-container").style.display = "flex";
    window.koumanApp = new KoumanApp(profileId);
  };

  const restoreSession = async () => {
    const token = localStorage.getItem("kouma_jwt");
    if (!token) return null;
    const apiUrl = "";
    try {
      const res = await fetch(`${apiUrl}/api/v1/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) {
        localStorage.removeItem("kouma_jwt");
        localStorage.removeItem("kouma_active_profile");
        return null;
      }
      if (!res.ok) return null;
      const data = await res.json();
      if (!data.user || !["email", "google"].includes(data.user.auth_provider)) {
        localStorage.removeItem("kouma_jwt");
        localStorage.removeItem("kouma_active_profile");
        return null;
      }
      return cacheAuthenticatedUser(data.user);
    } catch {
      return null;
    }
  };

  restoreSession().then((profileId) => {
    if (profileId) {
      openApp(profileId);
      return;
    }
    document.getElementById("login-screen").style.visibility = "visible";
    new LoginScreen(openApp);
  });
});
