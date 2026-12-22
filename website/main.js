// =============================================================
// YUKSAK ACADEMY - MAIN APPLICATION ENGINE
// Clean White Theme Edition | Complete PDD (1385 Q) System
// =============================================================

// -------------------------------------------------------------
// 1. Language Toggle & Translation Engine
// -------------------------------------------------------------
const langBtn = document.getElementById('lang-toggle');
const languages = ['ru', 'uz', 'en'];
let currentLang = localStorage.getItem('yuksak_lang') || 'ru'; // Default to RU

window.updateLanguage = function(lang) {
    currentLang = lang;
    localStorage.setItem('yuksak_lang', lang);
    if (langBtn) {
        langBtn.textContent = lang.toUpperCase();
    }
    
    const elements = document.querySelectorAll('[data-ru]');
    elements.forEach(el => {
        const text = el.getAttribute('data-' + lang);
        if (text) {
            if (el.tagName === 'INPUT' && (el.type === 'button' || el.type === 'submit')) {
                el.value = text;
            } else if (el.tagName === 'INPUT' && el.type === 'text') {
                el.placeholder = text;
            } else {
                el.textContent = text;
            }
        }
    });

    // Refresh interactive terminal text language safely if defined
    const activeCmd = document.getElementById('terminal-interactive-cmd');
    if (activeCmd && typeof window.runTermCmd === 'function') {
        window.runTermCmd(activeCmd.textContent, true);
    }

    if (typeof window.loadDynamicCourses === 'function') {
        window.loadDynamicCourses();
    }
    if (typeof window.loadHomeworkDashboard === 'function') {
        window.loadHomeworkDashboard();
    }
    if (typeof window.loadLeaderboard === 'function') {
        window.loadLeaderboard();
    }
};

if (langBtn) {
    langBtn.addEventListener('click', () => {
        const currentIndex = languages.indexOf(currentLang);
        const nextIndex = (currentIndex + 1) % languages.length;
        window.updateLanguage(languages[nextIndex]);
        
        langBtn.style.transform = 'scale(0.92)';
        setTimeout(() => {
            langBtn.style.transform = 'scale(1)';
        }, 120);
    });
}

// -------------------------------------------------------------
// 2. Interactive Terminal Simulator
// -------------------------------------------------------------
const terminalResponses = {
    help: {
        uz: `TIZIM BUYRUQLARI // SYSTEM COMMANDS:\n` +
            `- modules: Akademiyaning barcha o'quv kurslarini ko'rish\n` +
            `- pdd: Yangi 1385 ta Yo'l Harakati Qoidalari testlari\n` +
            `- secure: Total Security xavfsizlik shifrlarini tahlil qilish\n` +
            `- status: Platformaning onlayn ish holatini ko'rish\n` +
            `- clear: Terminal ekranini tozalash`,
        ru: `СИСТЕМНЫЕ КОМАНДЫ // SYSTEM COMMANDS:\n` +
            `- modules: Показать все учебные курсы Академии\n` +
            `- pdd: Все новые 1385 вопросов ПДД Узбекистана\n` +
            `- secure: Проанализировать протоколы Total Security\n` +
            `- status: Проверить онлайн статус платформы\n` +
            `- clear: Очистить экран терминала`,
        en: `SYSTEM COMMANDS // SYSTEM COMMANDS:\n` +
            `- modules: Show all educational courses of Academy\n` +
            `- pdd: All new 1385 Traffic Rules exam questions\n` +
            `- secure: Analyze Total Security shield protocols\n` +
            `- status: Check platform server online health\n` +
            `- clear: Clear terminal screen`
    },
    modules: {
        uz: `YUKSAK ACADEMY O'QUV KURSLARI:\n` +
            `[01] Telegram Botlar Yaratish (Aiogram & Telebot)\n` +
            `[02] Dizayn & Sun'iy Intellekt (AI)\n` +
            `[03] Rus Tili Kursi (A1-C1)\n` +
            `[04] Ingliz Tili Kursi (A1-C1)\n` +
            `>> Narxi: Oyiga 60,000 so'm (Noutbukdan foydalanish + AI mentor BEPUL!)`,
        ru: `КУРСЫ ОБУЧЕНИЯ YUKSAK ACADEMY:\n` +
            `[01] Создание Telegram Ботов (Aiogram & Telebot)\n` +
            `[02] Дизайн & Искусственный Интеллект (AI)\n` +
            `[03] Курс Русского Языка (A1-C1)\n` +
            `[04] Курс Английского Языка (A1-C1)\n` +
            `>> Стоимость: 60,000 сум/мес (вкл. пользование ноутбуком + ИИ наставник БЕСПЛАТНО!)`,
        en: `EDUCATIONAL COURSES YUKSAK ACADEMY:\n` +
            `[01] Telegram Bot Creation (Aiogram & Telebot)\n` +
            `[02] Design & Artificial Intelligence (AI)\n` +
            `[03] Russian Language Course (A1-C1)\n` +
            `[04] English Language Course (A1-C1)\n` +
            `>> Tuition: 60,000 UZS/month (Laptop usage + AI Tutor FREE!)`
    },
    pdd: {
        uz: `YO'L HARAKATI QOIDALARI TESTLARI:\n` +
            `- Jami savollar: 1385 ta yangi savol\n` +
            `- Jami biletlar: 139 ta rasmiy bilet\n` +
            `- Format: Imtihon (20 savol) yoki Bilet tanlash\n` +
            `- Tillar: O'zbek va Rus tillarida\n` +
            `>> Saytda bepul mavjud. 'startPddExam()' orqali boshlang!`,
        ru: `ЭКЗАМЕНАЦИОННЫЕ ТЕСТЫ ПДД:\n` +
            `- Всего вопросов: 1385 новых вопросов\n` +
            `- Всего билетов: 139 официальных билетов\n` +
            `- Режим: Экзамен (20 вопросов) или выбор любого билета\n` +
            `- Языки: Полностью на узбекском и русском языках\n` +
            `>> Доступно бесплатно на платформе прямо сейчас!`,
        en: `TRAFFIC RULES EXAM TESTS:\n` +
            `- Total questions: 1385 brand new questions\n` +
            `- Total tickets: 139 official tickets\n` +
            `- Modes: 20-question exam or any ticket selection\n` +
            `- Languages: Uzbek and Russian\n` +
            `>> Available 100% free on platform!`
    },
    secure: {
        uz: `TOTAL SECURITY XAVFSIZLIK HISOBOTI:\n` +
            `[PROTECT-1] Nusxalashni taqiqlash: FAOL\n` +
            `[PROTECT-2] Anti-Xaker FireWall: ISHLAMOQDA\n` +
            `[PROTECT-3] Shaxsiy ma'lumotlar shifrlandi (AES-256)\n` +
            `>> XAVFSIZLIK DARAJASI: 100% MAKSIMAL`,
        ru: `ОТЧЕТ СИСТЕМЫ TOTAL SECURITY:\n` +
            `[PROTECT-1] Запрет копирования: АКТИВЕН\n` +
            `[PROTECT-2] Анти-Хакер FireWall: ЗАПУЩЕН\n` +
            `[PROTECT-3] База данных зашифрована по стандарту AES-256\n` +
            `>> СТАТУС БЕЗОПАСНОСТИ: 100% МАКСИМАЛЬНЫЙ`,
        en: `TOTAL SECURITY SYSTEM SCAN REPORT:\n` +
            `[PROTECT-1] Copy protection: ACTIVE\n` +
            `[PROTECT-2] Anti-Hacker FireWall: RUNNING\n` +
            `[PROTECT-3] Databases encrypted using AES-256 standard\n` +
            `>> SECURITY SHIELD: 100% MAXIMUM STRENGTH`
    },
    status: {
        uz: `TIZIM PARAMETRLARI // SYSTEM METRICS:\n` +
            `- Server statusi: ONLAYN (100% Faol)\n` +
            `- Sun'iy intellekt (AI): 100% BEPUL VA CHEKSIZ\n` +
            `- PDD Test bazasi: 1385 SAVOL (139 BILET)\n` +
            `- Ta'lim narxi: 60,000 UZS/oy (+ Noutbukdan foydalanish)\n` +
            `- Asoschi: KAMOLOV.A // Platforma tayyor.`,
        ru: `ПАРАМЕТРЫ СИСТЕМЫ // SYSTEM METRICS:\n` +
            `- Статус сервера: ОНЛАЙН (100% Активен)\n` +
            `- Искусственный Интеллект: 100% БЕСПЛАТНЫЙ 24/7\n` +
            `- База тестов ПДД: 1385 ВОПРОСОВ (139 БИЛЕТОВ)\n` +
            `- Обучение: 60,000 UZS/месяц (+ пользование ноутбуком)\n` +
            `- Основатель: KAMOLOV.A // Платформа полностью готова.`,
        en: `SYSTEM METRICS // SYSTEM METRICS:\n` +
            `- Server status: ONLINE (100% Active)\n` +
            `- Artificial Intelligence: 100% FREE 24/7\n` +
            `- PDD Questions: 1385 QUESTIONS (139 TICKETS)\n` +
            `- Tuition: 60,000 UZS/month (+ laptop usage included)\n` +
            `- Founder: KAMOLOV.A // Platform ready.`
    }
};

window.runTermCmd = function(cmd, quiet = false) {
    const cmdSpan = document.getElementById('terminal-interactive-cmd');
    const outputDiv = document.getElementById('terminal-interactive-output');
    
    if (!cmdSpan || !outputDiv) return;

    if (cmd === 'clear') {
        cmdSpan.textContent = 'clear';
        outputDiv.innerHTML = '';
        return;
    }

    cmdSpan.textContent = cmd;

    const responseObj = terminalResponses[cmd];
    if (responseObj) {
        const responseText = responseObj[currentLang] || responseObj['ru'] || responseObj['uz'];
        outputDiv.innerHTML = responseText.replace(/\n/g, '<br>');
        
        if (!quiet) {
            outputDiv.style.opacity = '0';
            setTimeout(() => {
                outputDiv.style.opacity = '1';
            }, 40);
        }
    } else {
        outputDiv.textContent = `yuksak: command not found: ${cmd}`;
    }
};

// -------------------------------------------------------------
// 3. Scroll Reveal Observer & Sticky Navbar
// -------------------------------------------------------------
if ('IntersectionObserver' in window) {
    const scrollObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('aos-animate');
                scrollObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1, rootMargin: '0px 0px -30px 0px' });

    document.querySelectorAll('[data-aos]').forEach(el => scrollObserver.observe(el));
} else {
    document.querySelectorAll('[data-aos]').forEach(el => {
        el.style.opacity = '1';
        el.style.transform = 'none';
    });
}

const navbar = document.querySelector('.navbar');
if (navbar) {
    window.addEventListener('scroll', () => {
        if (window.scrollY > 40) {
            navbar.style.top = '0.5rem';
            navbar.style.boxShadow = '0 8px 30px rgba(0, 0, 0, 0.08)';
        } else {
            navbar.style.top = '1.2rem';
            navbar.style.boxShadow = '0 4px 20px rgba(0, 0, 0, 0.06)';
        }
    });
}

// -------------------------------------------------------------
// 4. User Session & Auth Modals
// -------------------------------------------------------------
let currentUser = null;
let selectedTariffForPayment = 'standard';

function loadUserSession() {
    const saved = localStorage.getItem('yuksak_user');
    if (saved) {
        try {
            currentUser = JSON.parse(saved);
            updateNavUserButton();
            fetch('/api/me', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ user_id: currentUser.id })
            }).then(res => res.json()).then(data => {
                if (data.success && data.user) {
                    currentUser = data.user;
                    localStorage.setItem('yuksak_user', JSON.stringify(currentUser));
                    updateNavUserButton();
                }
            }).catch(e => console.log('Session sync error:', e));
        } catch(e) {}
    }
}

function updateNavUserButton() {
    const navBtn = document.getElementById('nav-user-btn');
    const bottomLabel = document.getElementById('bottom-nav-user-label');
    if (currentUser) {
        const subBadge = (currentUser.sub && currentUser.sub !== 'none') ? `[${currentUser.sub.toUpperCase()}]` : '[БЕСПЛАТНО]';
        if (navBtn) navBtn.textContent = `👤 ${currentUser.name} ${subBadge}`;
        if (bottomLabel) bottomLabel.textContent = currentUser.name.split(' ')[0];
    } else {
        if (navBtn) navBtn.textContent = (currentLang === 'ru') ? '🔑 ВОЙТИ / РЕГИСТРАЦИЯ' : '🔑 KIRISH / REGISTRATION';
        if (bottomLabel) bottomLabel.textContent = (currentLang === 'ru') ? 'Кабинет' : 'Kabinet';
    }
}

window.openAuthModal = function() {
    const modal = document.getElementById('auth-modal');
    if (!modal) return;
    modal.classList.add('active');
    
    const loginForm = document.getElementById('auth-login-form');
    const regForm = document.getElementById('auth-register-form');
    const forgotForm = document.getElementById('auth-forgot-form');
    const tabsRow = document.getElementById('auth-tabs-row');
    const profileView = document.getElementById('auth-user-profile');
    const msgBox = document.getElementById('auth-msg-box');
    if (msgBox) msgBox.innerHTML = '';
    
    if (currentUser) {
        if (loginForm) loginForm.style.display = 'none';
        if (regForm) regForm.style.display = 'none';
        if (forgotForm) forgotForm.style.display = 'none';
        if (tabsRow) tabsRow.style.display = 'none';
        if (profileView) profileView.style.display = 'block';
        
        const profName = document.getElementById('prof-user-name');
        const profPhone = document.getElementById('prof-user-phone');
        const profEmail = document.getElementById('prof-user-email');
        const profTariff = document.getElementById('prof-user-tariff');
        const profSchool = document.getElementById('prof-user-school');
        const profXp = document.getElementById('prof-user-xp');
        
        if (profName) profName.textContent = currentUser.name;
        if (profPhone) profPhone.textContent = currentUser.phone || `ID: ${currentUser.id}`;
        if (profEmail) profEmail.textContent = currentUser.email ? `📧 ${currentUser.email}` : '';
        if (profSchool) profSchool.textContent = currentUser.school_name || 'Yuksak Academy';
        if (profXp) {
            const p = currentUser.rating_points || 0;
            const lv = getClientLevelInfo(p);
            profXp.textContent = `${p} / ${EXAM_MAX_POINTS} XP · ${getLevelLabel(lv)}`;
        }
        
        let subText = "БЕСПЛАТНЫЙ РЕЖИМ (60,000 сум/курс или все 4 — 230,000 сум/мес)";
        if (currentUser.sub && currentUser.sub !== 'none') {
            subText = (currentUser.sub === 'bundle_all')
                ? "✅ ВСЕ 4 КУРСА АКТИВНЫ (230,000 сум/мес)"
                : `✅ ОБУЧЕНИЕ АКТИВНО (${currentUser.sub.toUpperCase()})`;
        } else if (currentUser.step === 'awaiting_payment') {
            subText = "⏳ ЧЕК НА ПРОВЕРКЕ АДМИНИСТРАТОРОМ";
        }
        if (profTariff) profTariff.textContent = subText;

        if (typeof window.loadUserRating === 'function') window.loadUserRating(currentUser.id);
        if (typeof window.loadUserProgress === 'function') window.loadUserProgress(currentUser.id);
    } else {
        if (profileView) profileView.style.display = 'none';
        if (tabsRow) tabsRow.style.display = 'flex';
        window.switchAuthTab('login');
    }
};

window.closeAuthModal = function() {
    const modal = document.getElementById('auth-modal');
    if (modal) modal.classList.remove('active');
};

window.switchAuthTab = function(tab) {
    const loginForm = document.getElementById('auth-login-form');
    const regForm = document.getElementById('auth-register-form');
    const forgotForm = document.getElementById('auth-forgot-form');
    const loginBtn = document.getElementById('tab-login-btn');
    const regBtn = document.getElementById('tab-register-btn');
    const forgotBtn = document.getElementById('tab-forgot-btn');
    const msgBox = document.getElementById('auth-msg-box');
    if (msgBox) msgBox.innerHTML = '';

    if (loginForm) loginForm.style.display = (tab === 'login') ? 'block' : 'none';
    if (regForm) regForm.style.display = (tab === 'register') ? 'block' : 'none';
    if (forgotForm) forgotForm.style.display = (tab === 'forgot') ? 'block' : 'none';

    [loginBtn, regBtn, forgotBtn].forEach(b => {
        if (b) { b.className = 'btn-cyber-outline'; b.style.padding = '0.6rem 0.8rem'; }
    });
    const activeBtn = (tab === 'login') ? loginBtn : (tab === 'register' ? regBtn : forgotBtn);
    if (activeBtn) { activeBtn.className = 'btn-cyber-primary'; activeBtn.style.padding = '0.6rem 0.8rem'; }
    if (tab === 'register' && typeof window.loadSchoolsList === 'function') {
        window.loadSchoolsList();
    }
};

let customSchoolMode = false;
window.toggleCustomSchoolMode = function(forceVal = null) {
    const box = document.getElementById('reg-new-school-box');
    const btn = document.getElementById('btn-toggle-custom-school');
    const sel = document.getElementById('reg-school');
    customSchoolMode = (forceVal !== null) ? forceVal : !customSchoolMode;
    if (box) box.style.display = customSchoolMode ? 'block' : 'none';
    if (btn) btn.textContent = customSchoolMode ? '← Выбрать из готового списка школ' : '➕ Добавить свою школу (если нет в списке)';
    if (sel && customSchoolMode) sel.value = '__new__';
    if (sel && !customSchoolMode && sel.value === '__new__') sel.value = '';
};

window.toggleCustomSchoolInput = function() {
    const sel = document.getElementById('reg-school');
    if (sel && sel.value === '__new__') {
        window.toggleCustomSchoolMode(true);
    } else if (sel && sel.value !== '__new__') {
        window.toggleCustomSchoolMode(false);
    }
};

window.handleLoginSubmit = async function(e) {
    if (e) e.preventDefault();
    const phoneInput = document.getElementById('login-phone');
    const passwordInput = document.getElementById('login-password');
    const msgBox = document.getElementById('auth-msg-box');
    if (!phoneInput || !passwordInput) return;
    
    const loginVal = phoneInput.value.trim();
    const password = passwordInput.value;
    
    if (msgBox) msgBox.innerHTML = '<span style="color: var(--primary);">⏳ Вход в систему...</span>';
    
    try {
        const res = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ login: loginVal, phone: loginVal, password })
        });
        const data = await res.json();
        
        if (data.success) {
            currentUser = data.user;
            localStorage.setItem('yuksak_user', JSON.stringify(currentUser));
            updateNavUserButton();
            if (typeof window.loadHomeworkDashboard === 'function') window.loadHomeworkDashboard();
            if (typeof window.loadLeaderboard === 'function') window.loadLeaderboard();
            if (msgBox) msgBox.innerHTML = '<span style="color: var(--success); font-weight: bold;">✅ Успешный вход!</span>';
            setTimeout(() => { window.openAuthModal(); }, 450);
        } else {
            if (msgBox) msgBox.innerHTML = `<span style="color: var(--accent); font-weight: bold;">❌ ${data.error || 'Ошибка входа'}</span>`;
        }
    } catch(err) {
        if (msgBox) msgBox.innerHTML = '<span style="color: var(--accent);">❌ Ошибка подключения к серверу.</span>';
    }
};

let pendingRegData = null;
window.handleRegisterStepSubmit = async function(e) {
    if (e) e.preventDefault();
    const name = (document.getElementById('reg-name')?.value || '').trim();
    const email = (document.getElementById('reg-email')?.value || '').trim().toLowerCase();
    const phone = (document.getElementById('reg-phone')?.value || '').trim();
    const password = document.getElementById('reg-password')?.value || '';
    const schoolSelect = document.getElementById('reg-school');
    const school_id = (schoolSelect && schoolSelect.value && schoolSelect.value !== '__new__') ? schoolSelect.value : null;
    const new_school_name = (document.getElementById('reg-new-school-name')?.value || '').trim();
    const new_school_city = (document.getElementById('reg-new-school-city')?.value || '').trim();
    const msgBox = document.getElementById('auth-msg-box');

    if (!school_id && !new_school_name) {
        if (msgBox) msgBox.innerHTML = '<span style="color: var(--accent); font-weight: bold;">❌ Выберите школу или нажмите «Добавить свою школу»!</span>';
        return;
    }

    pendingRegData = { name, email, phone, password, school_id, new_school_name, new_school_city };
    if (msgBox) msgBox.innerHTML = '<span style="color: var(--primary);">⏳ Отправка кода подтверждения на почту...</span>';

    try {
        const res = await fetch('/api/register/send_code', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(pendingRegData)
        });
        const data = await res.json();
        if (data.success) {
            document.getElementById('reg-step-1').style.display = 'none';
            document.getElementById('reg-step-2').style.display = 'block';
            const lbl = document.getElementById('reg-verify-email-label');
            if (lbl) lbl.textContent = `Код для ${email} (отправлено с yuksakacademy644@gmail.com)`;
            if (msgBox) msgBox.innerHTML = `<span style="color: ${data.email_sent ? 'var(--success)' : '#d97706'}; font-weight: bold;">${data.message}</span>`;
        } else {
            if (msgBox) msgBox.innerHTML = `<span style="color: var(--accent); font-weight: bold;">❌ ${data.error || 'Ошибка отправки кода'}</span>`;
        }
    } catch(err) {
        if (msgBox) msgBox.innerHTML = '<span style="color: var(--accent);">❌ Ошибка подключения к серверу.</span>';
    }
};

window.resendRegisterCode = function() {
    if (pendingRegData) {
        window.handleRegisterStepSubmit(null);
    }
};

window.backToRegisterStep1 = function() {
    document.getElementById('reg-step-2').style.display = 'none';
    document.getElementById('reg-step-1').style.display = 'block';
    const msgBox = document.getElementById('auth-msg-box');
    if (msgBox) msgBox.innerHTML = '';
};

window.handleRegisterVerifySubmit = async function() {
    const code = (document.getElementById('reg-verify-code')?.value || '').trim();
    const email = (pendingRegData && pendingRegData.email) || (document.getElementById('reg-email')?.value || '').trim().toLowerCase();
    const msgBox = document.getElementById('auth-msg-box');
    if (!code) {
        if (msgBox) msgBox.innerHTML = '<span style="color: var(--accent); font-weight: bold;">❌ Введите 6-значный код с почты!</span>';
        return;
    }

    if (msgBox) msgBox.innerHTML = '<span style="color: var(--primary);">⏳ Проверка кода и создание аккаунта...</span>';
    try {
        const res = await fetch('/api/register/verify', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ...(pendingRegData || {}), email, code })
        });
        const data = await res.json();
        if (data.success) {
            currentUser = data.user;
            localStorage.setItem('yuksak_user', JSON.stringify(currentUser));
            updateNavUserButton();
            window.loadSchoolsList();
            window.loadLeaderboard();
            try { localStorage.setItem('yuksak_sync_ping', String(Date.now())); } catch(e) {}
            if (msgBox) msgBox.innerHTML = `<span style="color: var(--success); font-weight: bold;">✅ Регистрация завершена! Вы зачислены в: ${data.school_name || 'школу'}.</span>`;
            setTimeout(() => { window.openAuthModal(); }, 600);
        } else {
            if (msgBox) msgBox.innerHTML = `<span style="color: var(--accent); font-weight: bold;">❌ ${data.error || 'Неверный код'}</span>`;
        }
    } catch(err) {
        if (msgBox) msgBox.innerHTML = '<span style="color: var(--accent);">❌ Ошибка подключения к серверу.</span>';
    }
};

window.handleForgotSendCode = async function(e) {
    if (e) e.preventDefault();
    const email = (document.getElementById('forgot-email')?.value || '').trim().toLowerCase();
    const msgBox = document.getElementById('auth-msg-box');
    if (!email) return;
    if (msgBox) msgBox.innerHTML = '<span style="color: var(--primary);">⏳ Отправка кода восстановления...</span>';
    try {
        const res = await fetch('/api/password/send_reset_code', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email })
        });
        const data = await res.json();
        if (data.success) {
            document.getElementById('forgot-step-1').style.display = 'none';
            document.getElementById('forgot-step-2').style.display = 'block';
            if (msgBox) msgBox.innerHTML = `<span style="color: ${data.email_sent ? 'var(--success)' : '#d97706'}; font-weight: bold;">${data.message}</span>`;
        } else {
            if (msgBox) msgBox.innerHTML = `<span style="color: var(--accent); font-weight: bold;">❌ ${data.error || 'Не удалось отправить код'}</span>`;
        }
    } catch(err) {
        if (msgBox) msgBox.innerHTML = '<span style="color: var(--accent);">❌ Ошибка подключения к серверу.</span>';
    }
};

window.backToForgotStep1 = function() {
    document.getElementById('forgot-step-2').style.display = 'none';
    document.getElementById('forgot-step-1').style.display = 'block';
    const msgBox = document.getElementById('auth-msg-box');
    if (msgBox) msgBox.innerHTML = '';
};

window.handleForgotResetSubmit = async function() {
    const email = (document.getElementById('forgot-email')?.value || '').trim().toLowerCase();
    const code = (document.getElementById('forgot-code')?.value || '').trim();
    const new_password = document.getElementById('forgot-new-password')?.value || '';
    const msgBox = document.getElementById('auth-msg-box');

    if (!code || !new_password) {
        if (msgBox) msgBox.innerHTML = '<span style="color: var(--accent); font-weight: bold;">❌ Введите код и новый пароль!</span>';
        return;
    }

    if (msgBox) msgBox.innerHTML = '<span style="color: var(--primary);">⏳ Обновление пароля...</span>';
    try {
        const res = await fetch('/api/password/reset', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, code, new_password })
        });
        const data = await res.json();
        if (data.success) {
            window.switchAuthTab('login');
            document.getElementById('forgot-step-2').style.display = 'none';
            document.getElementById('forgot-step-1').style.display = 'block';
            const loginPhone = document.getElementById('login-phone');
            if (loginPhone) loginPhone.value = email;
            if (msgBox) msgBox.innerHTML = `<span style="color: var(--success); font-weight: bold;">${data.message}</span>`;
        } else {
            if (msgBox) msgBox.innerHTML = `<span style="color: var(--accent); font-weight: bold;">❌ ${data.error || 'Ошибка сброса пароля'}</span>`;
        }
    } catch(err) {
        if (msgBox) msgBox.innerHTML = '<span style="color: var(--accent);">❌ Ошибка подключения к серверу.</span>';
    }
};

window.loadUserProgress = async function(userId) {
    if (!userId) return;
    try {
        const res = await fetch('/api/my_progress', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: userId })
        });
        const data = await res.json();
        if (data.success) {
            const textEl = document.getElementById('prof-progress-text');
            const barEl = document.getElementById('prof-progress-bar');
            if (textEl) textEl.textContent = `${data.progress_percent}% (${data.lessons_completed} из ${data.total_lessons} уроков)`;
            if (barEl) barEl.style.width = `${data.progress_percent}%`;
        }
    } catch(e) {}
};

window.handleLogout = function() {
    currentUser = null;
    localStorage.removeItem('yuksak_user');
    updateNavUserButton();
    if (typeof window.loadHomeworkDashboard === 'function') window.loadHomeworkDashboard();
    if (typeof window.loadLeaderboard === 'function') window.loadLeaderboard();
    window.openAuthModal();
};

window.scrollToPricing = function() {
    const el = document.getElementById('pricing');
    if (el) el.scrollIntoView({ behavior: 'smooth' });
};

// -------------------------------------------------------------
// 5. Payment Modal Engine
// -------------------------------------------------------------
window.openPaymentModal = function(tariff = 'lang') {
    if (!currentUser) {
        alert(currentLang === 'ru' ? "Для оформления оплаты войдите в свой аккаунт!" : "To'lov qilish uchun avval tizimga kiring!");
        window.openAuthModal();
        return;
    }
    selectedTariffForPayment = tariff;
    const modal = document.getElementById('payment-modal');
    const titleTag = document.getElementById('pay-modal-tariff-title');

    const tariffInfo = {
        'bundle_all': {
            title: (currentLang === 'ru') ? "🎁 Все 4 курса на 1 месяц со скидкой (230,000 сум)" : (currentLang === 'en') ? "🎁 All 4 Courses — 1 Month Discount (230,000 UZS)" : "🎁 Barcha 4 ta kurs 1 oyga chegirma bilan (230,000 so'm)",
            price: 230000
        },
        'lang': { title: (currentLang === 'ru') ? "🇷🇺 Курс русского языка (60,000 сум)" : (currentLang === 'en') ? "🇷🇺 Russian Language Course (60,000 UZS)" : "🇷🇺 Rus Tili Kursi (60,000 so'm)", price: 60000 },
        'english': { title: (currentLang === 'ru') ? "🇬🇧 Курс английского языка (60,000 сум)" : (currentLang === 'en') ? "🇬🇧 English Language Course (60,000 UZS)" : "🇬🇧 Ingliz Tili Kursi (60,000 so'm)", price: 60000 },
        'prog': { title: (currentLang === 'ru') ? "🤖 Telegram Боты (60,000 сум)" : (currentLang === 'en') ? "🤖 Telegram Bots Course (60,000 UZS)" : "🤖 Telegram Botlar Yaratish (60,000 so'm)", price: 60000 },
        'pdd': { title: (currentLang === 'ru') ? "🚗 Тесты на Права ПДД (60,000 сум)" : (currentLang === 'en') ? "🚗 Driving Rules PDD Tests (60,000 UZS)" : "🚗 Yo'l Harakati Qoidalari PDD (60,000 so'm)", price: 60000 }
    };

    let info = tariffInfo[tariff];
    if (!info && Array.isArray(window.loadedCoursesCache)) {
        const dynamicCourse = window.loadedCoursesCache.find(c => c.id === tariff);
        if (dynamicCourse) {
            const cTitle = (currentLang === 'ru' && dynamicCourse.title_ru) ? dynamicCourse.title_ru : dynamicCourse.title;
            const cPrice = (dynamicCourse.price || 60000).toLocaleString();
            info = {
                title: `${dynamicCourse.icon || '🎬'} ${cTitle} (${cPrice} сум + 💻 Ноутбук)`,
                price: dynamicCourse.price || 60000
            };
        }
    }
    if (!info) {
        info = { title: `Курс (${tariff}) — 60,000 сум + Ноутбук`, price: 60000 };
    }

    if (titleTag) {
        titleTag.textContent = info.title;
    }
    if (modal) modal.classList.add('active');
};

window.closePaymentModal = function() {
    const modal = document.getElementById('payment-modal');
    if (modal) modal.classList.remove('active');
};

window.handlePaymentSubmit = async function(e) {
    if (e) e.preventDefault();
    if (!currentUser) return;
    
    const fileInput = document.getElementById('pay-receipt-file');
    const msgBox = document.getElementById('payment-msg-box');
    
    if (!fileInput.files || !fileInput.files[0]) {
        if (msgBox) msgBox.innerHTML = '<span style="color: var(--accent);">Пожалуйста, выберите фото квитанции/чека!</span>';
        return;
    }
    
    const formData = new FormData();
    formData.append('user_id', currentUser.id);
    formData.append('tariff', selectedTariffForPayment);
    formData.append('receipt', fileInput.files[0]);
    
    if (msgBox) msgBox.innerHTML = '<span style="color: var(--primary);">⏳ Загрузка чека...</span>';
    
    try {
        const res = await fetch('/api/submit_payment', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        
        if (data.success) {
            currentUser = data.user;
            localStorage.setItem('yuksak_user', JSON.stringify(currentUser));
            updateNavUserButton();
            if (msgBox) msgBox.innerHTML = '<span style="color: var(--success); font-weight: bold;">✅ Чек успешно отправлен! Администратор подтвердит доступ в ближайшее время.</span>';
            setTimeout(() => { window.closePaymentModal(); }, 2000);
        } else {
            if (msgBox) msgBox.innerHTML = `<span style="color: var(--accent);">❌ ${data.error || 'Ошибка загрузки'}</span>`;
        }
    } catch(err) {
        if (msgBox) msgBox.innerHTML = '<span style="color: var(--accent);">❌ Ошибка связи с сервером.</span>';
    }
};

// -------------------------------------------------------------
// 6. Course Player Engine (Live Sync Without Restart)
// -------------------------------------------------------------
let activeCourseData = null;
let currentLessonIndex = 0;
window.loadedCoursesCache = [];

function renderLessonsPreviewHTML(course) {
    const lessons = course.lessons || [];
    if (lessons.length === 0) {
        return `<div style="font-size: 0.78rem; color: #94a3b8; font-style: italic;">${currentLang === 'ru' ? 'Видеоуроки скоро появятся...' : 'Video darslar tez orada...'}</div>`;
    }
    const items = lessons.slice(0, 4).map((l, idx) => `
        <button type="button" onclick="openCoursePlayer('${course.id}', ${idx})" style="display: inline-flex; align-items: center; gap: 4px; background: #f1f5f9; border: 1px solid #cbd5e1; color: #0f172a; padding: 0.25rem 0.55rem; border-radius: 6px; font-size: 0.74rem; font-weight: 700; cursor: pointer;">
            <span>▶️</span><span>${l.title}</span>
        </button>
    `).join('');
    const more = lessons.length > 4
        ? `<span style="font-size: 0.74rem; color: #2563eb; font-weight: 800; padding: 0.25rem 0.4rem;">+${lessons.length - 4} ещё</span>`
        : '';
    return `<div style="display: flex; flex-wrap: wrap; gap: 0.35rem; align-items: center;">${items}${more}</div>`;
}

// Dynamic Courses Loader (loads real courses, high-res covers and video lessons from DB)
window.loadDynamicCourses = async function() {
    const container = document.getElementById('dynamic-courses-container');
    if (!container) return;

    try {
        const res = await fetch('/api/courses?_t=' + Date.now(), { cache: 'no-store' });
        const courses = await res.json();
        if (!courses || !Array.isArray(courses)) return;

        window.loadedCoursesCache = courses;
        const activeIds = new Set(courses.map(c => c.id));

        // Remove previously dynamically appended cards if deleted in admin
        container.querySelectorAll('.course-card-v3[data-dynamic-course="1"]').forEach(el => {
            const cid = el.getAttribute('data-course-id');
            if (cid && !activeIds.has(cid)) {
                el.remove();
            }
        });

        // Default high-res covers map
        const coversMap = {
            'prog': 'assets/yuksak_academy_course_programming_new_1778757384924.png',
            'design': 'assets/yuksak_academy_course_accounting_new_1778757408226.png',
            'english': 'assets/course_english_lang.png',
            'lang': 'https://images.unsplash.com/photo-1546410531-bb4caa6b424d?auto=format&fit=crop&q=80&w=800'
        };

        courses.forEach(c => {
            const countEl = document.getElementById(`cnt-${c.id}`);
            const previewEl = document.getElementById(`lessons-preview-${c.id}`);
            const cardEl = document.getElementById(`course-card-${c.id}`);
            const cnt = (c.lessons && c.lessons.length) || 0;
            const price = c.price || 60000;

            if (countEl) {
                if (cnt > 0) {
                    countEl.textContent = (currentLang === 'ru') 
                        ? `${cnt} видеоуроков готово к просмотру` 
                        : `${cnt} ta video dars tayyor`;
                    countEl.style.color = '#16a34a';
                } else {
                    countEl.textContent = (currentLang === 'ru') 
                        ? `Видеоуроки готовы к выгрузке` 
                        : `Video darslar yuklanmoqda`;
                    countEl.style.color = '#2563eb';
                }
            }

            if (previewEl) {
                previewEl.innerHTML = renderLessonsPreviewHTML(c);
            }

            if (cardEl) {
                const priceEl = cardEl.querySelector('.course-price-val');
                if (priceEl) priceEl.textContent = price.toLocaleString();
            }

            // If a custom new course was created by admin, append its modern card immediately
            if (!cardEl) {
                const title = (currentLang === 'ru' && c.title_ru) ? c.title_ru : c.title;
                const desc = (currentLang === 'ru' && c.description_ru) ? c.description_ru : c.description;
                const cover = c.image_url || coversMap[c.id] || 'assets/yuksak_academy_course_programming_new_1778757384924.png';

                const newCard = document.createElement('div');
                newCard.className = 'course-card-v3';
                newCard.id = `course-card-${c.id}`;
                newCard.setAttribute('data-dynamic-course', '1');
                newCard.setAttribute('data-course-id', c.id);
                newCard.style.cssText = 'background: #ffffff; border: 1.5px solid #e2e8f0; border-radius: 20px; overflow: hidden; box-shadow: 0 10px 30px rgba(15, 23, 42, 0.06); display: flex; flex-direction: column; opacity: 1 !important; visibility: visible !important;';

                const hwBtn = ['lang', 'english', 'prog', 'pdd'].includes(c.id)
                    ? `<button onclick="openCourseHomework('${c.id}')" class="btn-cyber-outline" style="padding: 0.75rem 0.95rem; font-size: 0.82rem; border-color: #10b981; color: #059669; border-radius: 10px; font-weight: 800;">📝 ${(currentLang === 'ru') ? 'ДЗ (/10)' : 'UYGA VAZIFA (/10)'}</button>`
                    : '';
                const finalExamBtn = `<button onclick="startFinalExam('${c.id}')" class="btn-cyber-outline" style="padding: 0.75rem 0.95rem; font-size: 0.82rem; border-color: #cbd5e1; border-radius: 10px; font-weight: 700;">🎓 ${(currentLang === 'ru') ? 'ЭКЗАМЕН (400–1000)' : 'IMTIHON (400–1000)'}</button>`;

                newCard.innerHTML = `
                    <div class="course-header-v3" style="height: 190px; background-image: url('${cover}'); background-size: cover; background-position: center; position: relative; display: flex; flex-direction: column; justify-content: space-between; padding: 1.2rem;">
                        <div style="position: absolute; inset: 0; background: linear-gradient(180deg, rgba(15, 23, 42, 0.25) 0%, rgba(15, 23, 42, 0.85) 100%);"></div>
                        <div style="position: relative; z-index: 2; display: flex; justify-content: space-between; align-items: center;">
                            <span style="background: #2563eb; color: #fff; padding: 0.3rem 0.75rem; border-radius: 20px; font-size: 0.75rem; font-weight: 800; letter-spacing: 0.5px;">${c.icon || '🎬'} ${c.badge || 'ONLINE'}</span>
                            <span style="background: rgba(0,0,0,0.55); backdrop-filter: blur(8px); color: #fff; padding: 0.25rem 0.65rem; border-radius: 6px; font-size: 0.75rem; font-family: var(--font-mono); font-weight: 700;">${c.id.toUpperCase()}</span>
                        </div>
                        <div style="position: relative; z-index: 2; display: flex; gap: 0.4rem; flex-wrap: wrap;">
                            <span style="background: rgba(255,255,255,0.2); backdrop-filter: blur(8px); color: #fff; font-size: 0.75rem; font-weight: 700; padding: 0.25rem 0.6rem; border-radius: 6px;">⚡ Практический курс</span>
                            <span style="background: rgba(16, 185, 129, 0.9); color: #fff; font-size: 0.72rem; font-weight: 800; padding: 0.25rem 0.6rem; border-radius: 6px;">💻 + Ноутбук</span>
                        </div>
                    </div>
                    <div class="course-body-v3" style="padding: 1.8rem; display: flex; flex-direction: column; flex: 1;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.8rem;">
                            <span style="background: #eff6ff; color: #2563eb; padding: 0.3rem 0.75rem; border-radius: 8px; font-size: 0.8rem; font-weight: 800; font-family: var(--font-mono);">
                                📹 <span id="cnt-${c.id}">${cnt > 0 ? cnt + ((currentLang === 'ru') ? ' видеоуроков готово к просмотру' : ' ta video dars tayyor') : ((currentLang === 'ru') ? 'Видеоуроки доступны' : 'Video darslar tizimda')}</span>
                            </span>
                            <div style="text-align: right;">
                                <span class="course-price-val" style="font-size: 1.35rem; font-weight: 900; color: #0f172a;">${price.toLocaleString()}</span>
                                <span style="font-size: 0.8rem; font-weight: 700; color: #64748b;">UZS</span>
                            </div>
                        </div>
                        <h4 style="margin: 0 0 0.6rem; font-size: 1.35rem; font-weight: 800; color: #0f172a;">${title}</h4>
                        <p style="color: #64748b; font-size: 0.92rem; line-height: 1.6; margin-bottom: 0.9rem; min-height: 48px;">
                            ${desc || ((currentLang === 'ru') ? 'Практический видеокурс с интерактивным обучением и заданиями.' : 'Amaliy video kurs va topshiriqlar.')}
                        </p>
                        <div style="background: #ecfdf5; border: 1px solid #a7f3d0; color: #065f46; border-radius: 10px; padding: 0.5rem 0.75rem; font-size: 0.8rem; font-weight: 700; margin-bottom: 0.9rem;">
                            ${(currentLang === 'ru') ? `💻 Пользование ноутбуком включено в стоимость (${price.toLocaleString()} сум)` : `💻 Noutbukdan foydalanish narx ichiga kiritilgan (${price.toLocaleString()} so'm)`}
                        </div>
                        <div id="lessons-preview-${c.id}" style="margin-bottom: 1rem;">${renderLessonsPreviewHTML(c)}</div>
                        <div style="margin-top: auto; margin-bottom: 1.2rem;">
                            <div style="display: flex; gap: 0.6rem; flex-wrap: wrap;">
                                <button onclick="openCoursePlayer('${c.id}')" class="btn-cyber-primary" style="padding: 0.75rem 1.2rem; font-size: 0.88rem; font-weight: 800; background: linear-gradient(135deg, #2563eb, #1d4ed8); border-radius: 10px; box-shadow: 0 4px 15px rgba(37,99,235,0.25);">▶️ ${(currentLang === 'ru') ? 'СМОТРЕТЬ УРОКИ' : 'DARSLARGA KIRISH'}</button>
                                ${hwBtn}
                                ${finalExamBtn}
                                <button onclick="openPaymentModal('${c.id}')" class="btn-cyber-outline" style="padding: 0.75rem 0.95rem; font-size: 0.82rem; border-color: #2563eb; color: #2563eb; border-radius: 10px; font-weight: 800;">💳 ${(currentLang === 'ru') ? `КУПИТЬ (${Math.round(price/1000)}k)` : `SOTIB OLISH (${Math.round(price/1000)}k)`}</button>
                            </div>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; border-top: 1px solid #f1f5f9; padding-top: 1rem; font-size: 0.82rem;">
                            <div style="display: flex; align-items: center; gap: 0.4rem; color: #16a34a; font-weight: 700;">
                                <span class="pulse-dot"></span>
                                <span>${(currentLang === 'ru') ? 'ДОСТУПЕН' : 'TIZIMDA'}</span>
                            </div>
                            <span style="color: #64748b; font-weight: 700;">⭐ 5.0 [ CERTIFIED ]</span>
                        </div>
                    </div>
                `;
                container.appendChild(newCard);
            }
        });
    } catch(e) {
        console.error('Error in loadDynamicCourses:', e);
    }
};

window.openCoursePlayer = async function(courseId, startLessonIdx = 0) {
    if (!currentUser) {
        alert(currentLang === 'ru' ? "Для просмотра уроков войдите в аккаунт!" : "Darslarni ko'rish uchun avval tizimga kiring!");
        window.openAuthModal();
        return;
    }

    if (!currentUser.sub || currentUser.sub === 'none') {
        const msg = currentLang === 'ru'
            ? "Для доступа к урокам требуется активная подписка на курс (60,000 сум, включая пользование ноутбуком). Оплатите тариф в разделе ниже!"
            : "Darslarni ochish uchun faol ta'lim tarifi (60,000 so'm, noutbukdan foydalanish bilan) talab qilinadi. Tariflar bo'limidan to'lov qiling!";
        alert(msg);
        window.scrollToPricing();
        return;
    }

    try {
        const res = await fetch('/api/courses?_t=' + Date.now(), { cache: 'no-store' });
        const courses = await res.json();
        const found = courses.find(c => c.id === courseId) || courses[0];

        if (!found || !found.lessons || found.lessons.length === 0) {
            alert(currentLang === 'ru'
                ? "Для этого курса ещё загружаются видеоуроки преподавателем. Пожалуйста, зайдите позже!"
                : "Ushbu kurs uchun hali video darslar yuklanmagan. Tez orada yuklanadi!");
            return;
        }

        activeCourseData = found;
        currentLessonIndex = Math.min(startLessonIdx || 0, found.lessons.length - 1);

        const titleEl = document.getElementById('player-course-title');
        if (titleEl) {
            const t = (currentLang === 'ru' && found.title_ru) ? found.title_ru : found.title;
            titleEl.textContent = `📚 ${t.toUpperCase()}`;
        }

        renderCourseLessons();
        loadLessonDetails(currentLessonIndex);

        const modal = document.getElementById('course-player-modal');
        if (modal) modal.classList.add('active');
    } catch(e) {
        alert("Ошибка при загрузке курса.");
    }
};

window.closeCoursePlayer = function() {
    const modal = document.getElementById('course-player-modal');
    if (modal) modal.classList.remove('active');
    const video = document.getElementById('player-video');
    if (video) video.pause();
};

function renderCourseLessons() {
    const container = document.getElementById('player-lessons-list');
    if (!container || !activeCourseData) return;

    container.innerHTML = '';
    activeCourseData.lessons.forEach((l, index) => {
        const btn = document.createElement('button');
        btn.className = (index === currentLessonIndex) ? 'btn-cyber-primary' : 'btn-cyber-outline';
        btn.style.textAlign = 'left';
        btn.style.fontSize = '0.85rem';
        btn.style.padding = '0.6rem 0.8rem';
        btn.style.width = '100%';
        btn.style.marginBottom = '6px';
        btn.innerHTML = `${l.title} <span style="float:right; opacity:0.8;">⏱ ${l.duration}</span>`;
        btn.onclick = () => window.selectLesson(index);
        container.appendChild(btn);
    });
}

window.selectLesson = function(index) {
    currentLessonIndex = index;
    renderCourseLessons();
    loadLessonDetails(index);
};

function loadLessonDetails(index) {
    if (!activeCourseData || !activeCourseData.lessons || !activeCourseData.lessons[index]) return;
    const lesson = activeCourseData.lessons[index];

    const titleEl = document.getElementById('player-lesson-title');
    const summaryEl = document.getElementById('player-lesson-summary');
    const taskEl = document.getElementById('player-lesson-task');

    if (titleEl) titleEl.textContent = lesson.title;
    if (summaryEl) summaryEl.textContent = lesson.summary || ((currentLang === 'ru') ? "Описание урока отсутствует." : "Darslik tavsifi ko'rsatilmagan.");
    if (taskEl) taskEl.textContent = lesson.assignment || ((currentLang === 'ru') ? "Пройдите интерактивное домашнее задание ниже и получите оценку до 10 баллов!" : "Quyidagi interaktiv uyga vazifani yeching va 10 ballgacha baho oling!");

    const hwBtn = document.getElementById('player-hw-launch-btn');
    if (hwBtn && activeCourseData) {
        const hasHw = ['lang', 'english', 'prog', 'pdd'].includes(activeCourseData.id);
        hwBtn.style.display = hasHw ? 'inline-flex' : 'none';
        const hwNum = (index % 5) + 1;
        hwBtn.textContent = (currentLang === 'ru')
            ? `📝 Решить ДЗ №${hwNum} к этому уроку (0–10)`
            : (currentLang === 'en')
                ? `📝 Solve HW #${hwNum} for this lesson (0–10)`
                : `📝 ${hwNum}-uyga vazifani yechish (0–10)`;
    }

    const video = document.getElementById('player-video');
    if (video) {
        if (lesson.video_url) {
            video.src = lesson.video_url;
            video.load();
        } else {
            video.removeAttribute('src');
            video.load();
        }
    }

    // Record student learning progress for this lesson
    if (currentUser && currentUser.id && lesson.id && activeCourseData) {
        fetch('/api/progress/lesson', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: currentUser.id,
                course_id: activeCourseData.id,
                lesson_id: lesson.id
            })
        }).catch(() => {});
    }
}

window.sendLessonAiQuery = async function() {
    const input = document.getElementById('lesson-ai-input');
    const chatBox = document.getElementById('lesson-ai-box');
    if (!input || !chatBox) return;
    
    const text = input.value.trim();
    if (!text) return;
    
    chatBox.innerHTML += `<div style="color: var(--primary); margin-top: 6px; font-weight: 600;">👤 Вы: ${text}</div>`;
    input.value = '';
    chatBox.scrollTop = chatBox.scrollHeight;
    
    const tempBot = document.createElement('div');
    tempBot.style.color = 'var(--text-main)';
    tempBot.textContent = '🤖 ИИ думает...';
    chatBox.appendChild(tempBot);
    
    try {
        const res = await fetch('/assistant/query', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: text, lang: currentLang || 'ru' })
        });
        const data = await res.json();
        tempBot.textContent = `🤖 ${data.answer || 'Ответ не получен.'}`;
    } catch(e) {
        tempBot.textContent = '🤖 Ошибка связи с ИИ.';
    }
    chatBox.scrollTop = chatBox.scrollHeight;
};

// -------------------------------------------------------------
// 7. Web AI Assistant Modal (100% Free & 24/7)
// -------------------------------------------------------------
window.openAiAssistantModal = function() {
    const modal = document.getElementById('ai-assistant-modal');
    if (modal) modal.classList.add('active');
};

window.closeAiAssistantModal = function() {
    const modal = document.getElementById('ai-assistant-modal');
    if (modal) modal.classList.remove('active');
};

window.sendWebAiQuery = async function() {
    const input = document.getElementById('web-ai-input');
    const chatBox = document.getElementById('web-ai-chat');
    if (!input || !chatBox) return;
    
    const text = input.value.trim();
    if (!text) return;
    
    const userMsg = document.createElement('div');
    userMsg.className = 'web-ai-msg user';
    userMsg.textContent = text;
    chatBox.appendChild(userMsg);
    input.value = '';
    chatBox.scrollTop = chatBox.scrollHeight;
    
    const botMsg = document.createElement('div');
    botMsg.className = 'web-ai-msg bot';
    botMsg.textContent = (currentLang === 'ru') ? '🤖 ИИ печатает ответ...' : '🤖 AI javob tayyorlamoqda...';
    chatBox.appendChild(botMsg);
    chatBox.scrollTop = chatBox.scrollHeight;
    
    try {
        const response = await fetch('/assistant/query', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: text, lang: currentLang || 'ru' })
        });
        const data = await response.json();
        botMsg.textContent = data.answer || 'Ответ не получен.';
    } catch (e) {
        botMsg.textContent = '🤖 Ошибка при связи с AI наставником.';
    }
    chatBox.scrollTop = chatBox.scrollHeight;
};

// Founder Modal
window.openFounderModal = function() {
    const modal = document.getElementById('founder-modal-overlay');
    if (modal) modal.classList.add('active');
};
window.closeFounderModal = function() {
    const modal = document.getElementById('founder-modal-overlay');
    if (modal) modal.classList.remove('active');
};

// -------------------------------------------------------------
// 8. Russian Placement Level Test Engine
// -------------------------------------------------------------
let currentTestQuestions = [];
let currentTestAnswers = {};
let currentQuestionIndex = 0;

window.startRussianPlacementTest = async function() {
    if (!currentUser) {
        alert(currentLang === 'ru' ? "Для прохождения теста войдите в систему!" : "Test topshirish uchun avval tizimga kiring!");
        window.openAuthModal();
        return;
    }
    
    const modal = document.getElementById('russian-test-modal');
    const body = document.getElementById('russian-test-body');
    if (!modal || !body) return;
    
    modal.classList.add('active');
    body.innerHTML = '<div style="text-align: center; padding: 2rem; color: var(--primary);">⏳ Загрузка вопросов теста...</div>';
    
    try {
        const res = await fetch('/api/russian_test');
        const data = await res.json();
        if (data.success && data.questions && data.questions.length > 0) {
            currentTestQuestions = data.questions;
            currentTestAnswers = {};
            currentQuestionIndex = 0;
            renderRussianTestQuestion();
        } else {
            body.innerHTML = '<div style="color: var(--accent); text-align: center;">Вопросы теста временно недоступны.</div>';
        }
    } catch(e) {
        body.innerHTML = '<div style="color: var(--accent); text-align: center;">Ошибка связи с сервером.</div>';
    }
};

window.closeRussianTestModal = function() {
    const modal = document.getElementById('russian-test-modal');
    if (modal) modal.classList.remove('active');
};

function renderRussianTestQuestion() {
    const body = document.getElementById('russian-test-body');
    if (!body || currentTestQuestions.length === 0) return;
    
    const q = currentTestQuestions[currentQuestionIndex];
    const total = currentTestQuestions.length;
    const progress = Math.round(((currentQuestionIndex + 1) / total) * 100);
    
    body.innerHTML = `
        <div style="margin-bottom: 0.8rem; display: flex; justify-content: space-between; font-size: 0.88rem; color: var(--text-muted); font-weight: 600;">
            <span>ВОПРОС ${currentQuestionIndex + 1} / ${total}</span>
            <span style="color: var(--primary);">Уровень: ${q.level}</span>
        </div>
        <div style="background: #f1f5f9; height: 6px; border-radius: 3px; margin-bottom: 1.5rem; overflow: hidden;">
            <div style="background: var(--primary); width: ${progress}%; height: 100%; transition: width 0.3s;"></div>
        </div>
        <h3 style="color: var(--text-main); font-size: 1.15rem; margin-bottom: 1.5rem; line-height: 1.5;">${q.question}</h3>
        <div style="display: flex; flex-direction: column; gap: 0.8rem; margin-bottom: 1.5rem;">
            ${[q.opt_a, q.opt_b, q.opt_c, q.opt_d].map((opt, i) => `
                <button onclick="window.selectRussianTestOption(${q.id}, ${i})" 
                        class="pdd-opt-btn" 
                        style="${currentTestAnswers[q.id] === i ? 'background: var(--primary-light); border-color: var(--primary); color: var(--primary); font-weight: bold;' : ''}">
                    <span class="pdd-opt-letter">${String.fromCharCode(65 + i)}</span>
                    <span>${opt}</span>
                </button>
            `).join('')}
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <button onclick="window.prevRussianQuestion()" class="btn-cyber-outline" ${currentQuestionIndex === 0 ? 'disabled style="opacity: 0.5;"' : ''}>⬅️ Назад</button>
            ${currentQuestionIndex === total - 1 ? 
                `<button onclick="window.submitRussianPlacementTest()" class="btn-cyber-primary">✅ ЗАВЕРШИТЬ ТЕСТ</button>` : 
                `<button onclick="window.nextRussianQuestion()" class="btn-cyber-primary">Далее ➡️</button>`
            }
        </div>
    `;
}

window.selectRussianTestOption = function(qid, optIndex) {
    currentTestAnswers[qid] = optIndex;
    renderRussianTestQuestion();
};

window.nextRussianQuestion = function() {
    if (currentQuestionIndex < currentTestQuestions.length - 1) {
        currentQuestionIndex++;
        renderRussianTestQuestion();
    }
};

window.prevRussianQuestion = function() {
    if (currentQuestionIndex > 0) {
        currentQuestionIndex--;
        renderRussianTestQuestion();
    }
};

window.submitRussianPlacementTest = async function() {
    const body = document.getElementById('russian-test-body');
    if (!body || !currentUser) return;
    
    body.innerHTML = '<div style="text-align: center; padding: 2rem; color: var(--primary);">⏳ Подсчет результатов...</div>';
    
    try {
        const res = await fetch('/api/submit_russian_test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: currentUser.id, answers: currentTestAnswers })
        });
        const data = await res.json();
        
        if (data.success) {
            body.innerHTML = `
                <div style="text-align: center; padding: 1.5rem 0;">
                    <div style="font-size: 3.5rem; margin-bottom: 0.5rem;">🎉</div>
                    <h2 style="color: var(--primary); font-size: 1.5rem; margin-bottom: 0.5rem;">ТЕСТ ЗАВЕРШЕН!</h2>
                    <p style="color: var(--text-muted); font-size: 0.95rem;">Ваш уровень владения русским языком:</p>
                    <div style="margin: 1.5rem 0; padding: 1.2rem; background: var(--primary-light); border: 2px solid var(--primary); border-radius: 12px;">
                        <h3 style="color: var(--text-main); font-size: 1.4rem;">${data.level}</h3>
                        <p style="color: var(--primary); margin-top: 0.5rem; font-size: 1.15rem; font-weight: bold;">Результат: ${data.score} / ${data.total} (${data.percentage}%)</p>
                    </div>
                    <p style="font-size: 0.88rem; color: var(--text-muted); margin-bottom: 1.5rem;">Результат зафиксирован в личном кабинете.</p>
                    <button onclick="window.closeRussianTestModal(); window.openAuthModal();" class="btn-cyber-primary">👤 В ЛИЧНЫЙ КАБИНЕТ</button>
                </div>
            `;
        } else {
            body.innerHTML = `<div style="color: var(--accent); text-align: center;">Ошибка: ${data.error || 'Не удалось рассчитать результат'}</div>`;
        }
    } catch(e) {
        body.innerHTML = '<div style="color: var(--accent); text-align: center;">Ошибка отправки на сервер.</div>';
    }
};

// =============================================================
// 9. PDD INTERACTIVE TEST ENGINE (1385 QUESTIONS | 139 TICKETS)
// =============================================================
let pddLang = localStorage.getItem('yuksak_pdd_lang') || 'ru'; // Default to RU
let pddQuestions = [];
let pddCurrentIndex = 0;
let pddUserAnswers = {}; // { questionIndex: chosenOptionIndex }
let pddAnswerRevealed = {}; // { questionIndex: true }
let pddScore = 0;
let pddMode = 'exam'; // 'exam' or 'bilet'
let pddActiveBilet = 1;
let pddTimerInterval = null;
let pddTimeRemaining = 20 * 60; // 20 minutes countdown for exam

window.openPddModal = function() {
    const modal = document.getElementById('pdd-test-modal');
    if (modal) {
        modal.classList.add('active');
        updatePddLangButtons();
    }
};

window.closePddModal = function() {
    const modal = document.getElementById('pdd-test-modal');
    if (modal) modal.classList.remove('active');
    if (pddTimerInterval) {
        clearInterval(pddTimerInterval);
        pddTimerInterval = null;
    }
};

window.switchPddLanguage = function(lang) {
    pddLang = lang;
    localStorage.setItem('yuksak_pdd_lang', lang);
    updatePddLangButtons();
    
    // If a test question is active, refresh the view immediately
    if (pddQuestions && pddQuestions.length > 0) {
        renderPddQuestion();
    }
};

function updatePddLangButtons() {
    const uzBtn = document.getElementById('pdd-lang-uz-btn');
    const ruBtn = document.getElementById('pdd-lang-ru-btn');
    if (uzBtn && ruBtn) {
        if (pddLang === 'ru') {
            ruBtn.className = 'pdd-lang-btn active';
            uzBtn.className = 'pdd-lang-btn';
        } else {
            uzBtn.className = 'pdd-lang-btn active';
            ruBtn.className = 'pdd-lang-btn';
        }
    }
}

// 9.1 Open Ticket Picker (Grid of all 139 tickets with search)
window.openPddTicketPicker = async function() {
    window.openPddModal();
    const body = document.getElementById('pdd-modal-body');
    const title = document.getElementById('pdd-modal-title');
    if (title) title.textContent = (pddLang === 'ru') ? "📋 ВЫБОР БИЛЕТА ПДД (1 - 139)" : "📋 PDD BILETINI TANLASH (1 - 139)";
    if (!body) return;
    
    body.innerHTML = '<div style="text-align: center; padding: 2.5rem; color: var(--primary);">⏳ Загрузка каталога билетов...</div>';
    
    try {
        const res = await fetch('/api/pdd/info');
        const data = await res.json();
        
        if (data.success && data.bilets) {
            const bilets = data.bilets;
            const searchPlaceholder = (pddLang === 'ru') ? "Поиск номера билета (1-139)..." : "Bilet raqamini qidirish (1-139)...";
            const infoText = (pddLang === 'ru') 
                ? `В базе доступно ${data.total_bilets} билетов (${data.total_questions} вопросов). Нажмите на любой билет для начала тренировки:` 
                : `Bazadagi barcha ${data.total_bilets} ta bilet (${data.total_questions} ta savol). Mashqni boshlash uchun istalgan biletni bosing:`;
            
            body.innerHTML = `
                <div style="margin-bottom: 1.2rem;">
                    <p style="color: var(--text-muted); font-size: 0.95rem; margin-bottom: 1rem;">${infoText}</p>
                    <input type="text" id="pdd-bilet-search-input" class="cyber-input" placeholder="${searchPlaceholder}" oninput="filterPddBilets()" style="margin-bottom: 0.8rem;">
                </div>
                <div class="pdd-ticket-grid" id="pdd-bilets-container">
                    ${bilets.map(b => `
                        <div class="pdd-bilet-pill" onclick="window.loadPddBilet(${b})">
                            <div style="font-size: 0.75rem; color: var(--text-muted);">${(pddLang === 'ru') ? 'Билет' : 'Bilet'}</div>
                            <div style="font-size: 1.15rem; color: var(--primary); font-weight: 800;">#${b}</div>
                        </div>
                    `).join('')}
                </div>
                <div style="margin-top: 1.5rem; text-align: center;">
                    <button onclick="window.startPddExam()" class="btn-cyber-primary" style="padding: 0.8rem 1.8rem;">📝 ${(pddLang === 'ru') ? 'Или сдать Экзамен (20 вопросов)' : 'Yoki Imtihon topshirish (20 ta savol)'}</button>
                </div>
            `;
        } else {
            body.innerHTML = '<div style="color: var(--accent); text-align: center;">Билеты не найдены.</div>';
        }
    } catch(e) {
        body.innerHTML = '<div style="color: var(--accent); text-align: center;">Ошибка при загрузке билетов.</div>';
    }
};

window.filterPddBilets = function() {
    const input = document.getElementById('pdd-bilet-search-input');
    const container = document.getElementById('pdd-bilets-container');
    if (!input || !container) return;
    
    const query = input.value.trim().toLowerCase();
    const pills = container.getElementsByClassName('pdd-bilet-pill');
    
    for (let pill of pills) {
        const text = pill.textContent.toLowerCase();
        pill.style.display = text.includes(query) ? '' : 'none';
    }
};

// 9.2 Load Specific Ticket
window.loadPddBilet = async function(biletNum) {
    pddMode = 'bilet';
    pddActiveBilet = biletNum;
    window.openPddModal();
    
    const body = document.getElementById('pdd-modal-body');
    const title = document.getElementById('pdd-modal-title');
    if (title) title.textContent = (pddLang === 'ru') ? `🚗 БИЛЕТ №${biletNum} (ПДД 2026)` : `🚗 ${biletNum}-SONLI BILET (PDD 2026)`;
    if (!body) return;
    
    body.innerHTML = `<div style="text-align: center; padding: 2.5rem; color: var(--primary);">⏳ Загрузка вопросов билета №${biletNum}...</div>`;
    
    try {
        const res = await fetch(`/api/pdd/bilet/${biletNum}?lang=${pddLang}`);
        const data = await res.json();
        
        if (data.success && data.questions && data.questions.length > 0) {
            initPddSession(data.questions, false);
        } else {
            body.innerHTML = '<div style="color: var(--accent); text-align: center;">Вопросы для этого билета не найдены.</div>';
        }
    } catch(e) {
        body.innerHTML = '<div style="color: var(--accent); text-align: center;">Ошибка связи с сервером.</div>';
    }
};

// 9.3 Start 20-Question Exam
window.startPddExam = async function() {
    pddMode = 'exam';
    window.openPddModal();
    
    const body = document.getElementById('pdd-modal-body');
    const title = document.getElementById('pdd-modal-title');
    if (title) title.textContent = (pddLang === 'ru') ? "📝 ЭКЗАМЕН ПДД (20 ВОПРОСОВ)" : "📝 PDD IMTIHONI (20 TA SAVOL)";
    if (!body) return;
    
    body.innerHTML = '<div style="text-align: center; padding: 2.5rem; color: var(--primary);">⏳ Формирование экзаменационного билета (20 случайных вопросов)...</div>';
    
    try {
        const res = await fetch(`/api/pdd/exam?lang=${pddLang}`);
        const data = await res.json();
        
        if (data.success && data.questions && data.questions.length > 0) {
            initPddSession(data.questions, true);
        } else {
            body.innerHTML = '<div style="color: var(--accent); text-align: center;">Не удалось сформировать экзамен.</div>';
        }
    } catch(e) {
        body.innerHTML = '<div style="color: var(--accent); text-align: center;">Ошибка связи с сервером.</div>';
    }
};

function initPddSession(questions, isExam) {
    pddQuestions = questions;
    pddCurrentIndex = 0;
    pddUserAnswers = {};
    pddAnswerRevealed = {};
    pddScore = 0;
    
    if (pddTimerInterval) {
        clearInterval(pddTimerInterval);
        pddTimerInterval = null;
    }
    
    if (isExam) {
        pddTimeRemaining = 20 * 60; // 20 minutes
        pddTimerInterval = setInterval(() => {
            pddTimeRemaining--;
            updatePddTimerDisplay();
            if (pddTimeRemaining <= 0) {
                clearInterval(pddTimerInterval);
                pddTimerInterval = null;
                alert((pddLang === 'ru') ? "⏰ Время экзамена истекло!" : "⏰ Imtihon vaqti tugadi!");
                window.finishPddTest();
            }
        }, 1000);
    }
    
    renderPddQuestion();
}

function updatePddTimerDisplay() {
    const timerEl = document.getElementById('pdd-timer-span');
    if (!timerEl) return;
    const mins = Math.floor(pddTimeRemaining / 60);
    const secs = pddTimeRemaining % 60;
    timerEl.textContent = `⏱ ${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

// 9.4 Render Current Question
function renderPddQuestion() {
    const body = document.getElementById('pdd-modal-body');
    if (!body || !pddQuestions || pddQuestions.length === 0) return;
    
    const q = pddQuestions[pddCurrentIndex];
    const total = pddQuestions.length;
    const progress = Math.round(((pddCurrentIndex + 1) / total) * 100);
    
    // Choose appropriate question text & options based on pddLang
    let qText = q.question_ru && pddLang === 'ru' ? q.question_ru : q.question_uz;
    let options = (pddLang === 'ru' && q.options_ru && q.options_ru.length > 0) ? q.options_ru : q.options_uz;
    if (!options || options.length === 0) options = q.options || [];
    
    const isAnswered = pddAnswerRevealed[pddCurrentIndex] === true;
    const chosen = pddUserAnswers[pddCurrentIndex];
    const correctIdx = q.correct;
    
    let timerHtml = '';
    if (pddMode === 'exam') {
        const mins = Math.floor(pddTimeRemaining / 60);
        const secs = pddTimeRemaining % 60;
        timerHtml = `<span id="pdd-timer-span" style="color: var(--accent); font-weight: 700;">⏱ ${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}</span>`;
    } else {
        timerHtml = `<span style="color: var(--primary); font-weight: 700;">${(pddLang === 'ru') ? 'Билет' : 'Bilet'} #${q.bilet || pddActiveBilet}</span>`;
    }
    
    body.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.8rem; font-size: 0.9rem;">
            <span style="color: var(--text-muted); font-weight: 700;">${(pddLang === 'ru') ? 'ВОПРОС' : 'SAVOL'} ${pddCurrentIndex + 1} / ${total}</span>
            ${timerHtml}
        </div>
        <div class="pdd-progress-bar-wrap">
            <div class="pdd-progress-fill" style="width: ${progress}%;"></div>
        </div>
        
        <div class="pdd-question-card">
            <div class="pdd-question-text">${qText}</div>
            
            <div class="pdd-options-list">
                ${options.map((opt, i) => {
                    let btnClass = "pdd-opt-btn";
                    if (isAnswered) {
                        if (i === correctIdx) {
                            btnClass += " correct";
                        } else if (i === chosen) {
                            btnClass += " wrong";
                        }
                    } else if (chosen === i) {
                        btnClass += " chosen";
                    }
                    
                    return `
                        <button class="${btnClass}" onclick="window.selectPddOption(${i})" ${isAnswered ? 'disabled' : ''}>
                            <span class="pdd-opt-letter">${String.fromCharCode(65 + i)}</span>
                            <span>${opt}</span>
                        </button>
                    `;
                }).join('')}
            </div>
            
            ${isAnswered ? `
                <div style="margin-top: 1.2rem; padding: 0.8rem 1rem; border-radius: 8px; font-weight: 600; font-size: 0.92rem; ${chosen === correctIdx ? 'background: #ecfdf5; color: #065f46; border: 1px solid #10b981;' : 'background: #fef2f2; color: #991b1b; border: 1px solid #ef4444;'}">
                    ${chosen === correctIdx 
                        ? ((pddLang === 'ru') ? '✅ Правильно! Отличный результат.' : "✅ To'g'ri! Ajoyib natija.") 
                        : ((pddLang === 'ru') ? `❌ Неверно. Правильный ответ: Вариант ${String.fromCharCode(65 + correctIdx)}.` : `❌ Noto'g'ri. To'g'ri javob: ${String.fromCharCode(65 + correctIdx)} varianti.`)}
                </div>
            ` : ''}
        </div>
        
        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 1rem;">
            <button onclick="window.prevPddQuestion()" class="btn-cyber-outline" ${pddCurrentIndex === 0 ? 'disabled style="opacity: 0.4;"' : ''}>⬅️ ${(pddLang === 'ru') ? 'Назад' : 'Orqaga'}</button>
            <div style="display: flex; gap: 10px;">
                <button onclick="window.openPddTicketPicker()" class="btn-cyber-outline" style="border-color: #cbd5e1; color: var(--text-muted);">${(pddLang === 'ru') ? '📋 Все билеты' : '📋 Barcha biletlar'}</button>
                ${pddCurrentIndex === total - 1 ? 
                    `<button onclick="window.finishPddTest()" class="btn-cyber-primary">🏁 ${(pddLang === 'ru') ? 'Завершить' : 'Yakunlash'}</button>` : 
                    `<button onclick="window.nextPddQuestion()" class="btn-cyber-primary">${(pddLang === 'ru') ? 'Далее ➡️' : 'Keyingisi ➡️'}</button>`
                }
            </div>
        </div>
    `;
}

// 9.5 Handle Answer Option Click
window.selectPddOption = function(optionIndex) {
    if (pddAnswerRevealed[pddCurrentIndex]) return;
    
    pddUserAnswers[pddCurrentIndex] = optionIndex;
    pddAnswerRevealed[pddCurrentIndex] = true;
    
    const q = pddQuestions[pddCurrentIndex];
    const isCorrect = (optionIndex === q.correct);
    if (isCorrect) {
        pddScore++;
    }
    
    // Automatically record mistake / resolve for logged-in user
    if (currentUser && q.id) {
        fetch('/api/mistakes/record', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: currentUser.id,
                course_id: (pddMode === 'final_course') ? pddActiveCourseId : 'pdd',
                question_id: q.id,
                is_correct: isCorrect
            })
        }).catch(() => {});
    }
    
    renderPddQuestion();
};

window.nextPddQuestion = function() {
    if (pddCurrentIndex < pddQuestions.length - 1) {
        pddCurrentIndex++;
        renderPddQuestion();
    }
};

window.prevPddQuestion = function() {
    if (pddCurrentIndex > 0) {
        pddCurrentIndex--;
        renderPddQuestion();
    }
};

// 9.6 Finish Test & Render Results (supports Final Exam 0-1000 scale & PDD)
window.finishPddTest = async function() {
    if (pddTimerInterval) {
        clearInterval(pddTimerInterval);
        pddTimerInterval = null;
    }

    const body = document.getElementById('pdd-modal-body');
    const title = document.getElementById('pdd-modal-title');
    if (!body) return;

    const total = pddQuestions.length || 1;
    const percentage = Math.round((pddScore / total) * 100);

    // Handle Final Qualification Exam on the 1000-point scale (400+ pass/norm, 1000 max excellent)
    if (pddMode === 'final_course') {
        const answersMap = {};
        pddQuestions.forEach((q, idx) => {
            if (q && q.id !== undefined && pddUserAnswers[idx] !== undefined) {
                answersMap[String(q.id)] = pddUserAnswers[idx];
            }
        });
        body.innerHTML = '<div style="text-align: center; padding: 2.5rem; color: var(--primary);">⏳ Подсчёт экзаменационного балла (шкала 0–1000)...</div>';
        try {
            const res = await fetch('/api/submit_final_exam', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    user_id: currentUser ? currentUser.id : '',
                    course_id: pddActiveCourseId,
                    answers: answersMap,
                    score: pddScore,
                    total: total
                })
            });
            const data = await res.json();
            const examScore = (data.exam_score !== undefined) ? data.exam_score : Math.round((pddScore / total) * 1000);
            const isPassed = Boolean(data.passed);
            const grade10 = (data.grade_10 !== undefined) ? data.grade_10 : Math.round((pddScore / total) * 10);
            const statusLbl = (currentLang === 'ru') ? (data.label_ru || (isPassed ? 'Сдал' : 'Не сдал'))
                : (currentLang === 'en') ? (data.label_en || (isPassed ? 'Passed' : 'Failed'))
                    : (data.label_uz || (isPassed ? "O'tdi" : "Topshira olmadi"));
            const badgeColor = data.badge_color || (isPassed ? '#059669' : '#dc2626');

            if (currentUser && data.new_rating_points !== undefined) {
                currentUser.rating_points = data.new_rating_points;
                localStorage.setItem('yuksak_user', JSON.stringify(currentUser));
                window.loadLeaderboard();
                if (typeof window.loadUserRating === 'function') window.loadUserRating(currentUser.id);
                if (typeof window.loadHomeworkDashboard === 'function') window.loadHomeworkDashboard(pddActiveCourseId);
            }

            if (title) title.textContent = (currentLang === 'ru') ? "🎓 РЕЗУЛЬТАТ ИТОГОВОГО ЭКЗАМЕНА" : "🎓 YAKUNIY IMTIHON NATIJASI";

            body.innerHTML = `
                <div style="text-align: center; padding: 1.8rem 1rem;">
                    <div style="font-size: 3.8rem; margin-bottom: 0.5rem;">${isPassed ? '🏆' : '😔'}</div>
                    <h2 style="font-size: 1.7rem; margin-bottom: 0.4rem; color: ${badgeColor}; font-weight: 900;">
                        ${examScore} / 1000 ${(currentLang === 'ru') ? 'БАЛЛОВ' : 'BALL'}
                    </h2>
                    <div style="display: inline-block; background: ${badgeColor}18; color: ${badgeColor}; border: 1.5px solid ${badgeColor}; padding: 0.35rem 1rem; border-radius: 20px; font-weight: 800; font-size: 0.95rem; margin-bottom: 1rem;">
                        ${statusLbl} · ${(currentLang === 'ru') ? 'Оценка' : 'Baho'}: ${grade10} / 10
                    </div>
                    <p style="color: #475569; font-size: 0.94rem; max-width: 520px; margin: 0 auto 1.4rem; line-height: 1.55;">
                        ${isPassed
                            ? ((currentLang === 'ru')
                                ? `Поздравляем! Вы сдали экзамен (проходной: 400–450 баллов, максимум: 1000). ${data.xp_earned ? `В рейтинг начислено +${data.xp_earned} XP!` : ''}`
                                : `Tabriklaymiz! Imtihondan o'tdingiz (o'tish: 400–450 ball, maksimum: 1000). ${data.xp_earned ? `Reytingga +${data.xp_earned} XP qo'shildi!` : ''}`)
                            : ((currentLang === 'ru')
                                ? `Вы набрали меньше 400 баллов — экзамен не сдан. Проходной минимум: 400–450 баллов, отличный максимум: 1000. Потренируйтесь в ДЗ и сдайте снова!`
                                : `Siz 400 balldan kam to'pladingiz — imtihon topshirilmadi. O'tish bali: 400–450, maksimum: 1000. Uyga vazifalarni yechib qaytadan topshiring!`)}
                    </p>
                    ${data.certificate_code ? `<div style="background: #ecfdf5; border: 1px dashed #10b981; border-radius: 10px; padding: 0.8rem 1rem; margin: 0 auto 1.3rem; max-width: 360px; font-family: var(--font-mono); color: #065f46; font-weight: 800;">📜 Сертификат: ${data.certificate_code}</div>` : ''}
                    <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.9rem; max-width: 480px; margin: 0 auto 1.5rem;">
                        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1rem;">
                            <div style="font-size: 1.5rem; font-weight: 900; color: #059669;">${pddScore}/${total}</div>
                            <div style="font-size: 0.78rem; color: #64748b;">${(currentLang === 'ru') ? 'Верно' : "To'g'ri"}</div>
                        </div>
                        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1rem;">
                            <div style="font-size: 1.5rem; font-weight: 900; color: ${badgeColor};">${examScore}</div>
                            <div style="font-size: 0.78rem; color: #64748b;">/ 1000</div>
                        </div>
                        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1rem;">
                            <div style="font-size: 1.5rem; font-weight: 900; color: #2563eb;">${data.level_info ? 'Ур. ' + data.level_info.level : '-'}</div>
                            <div style="font-size: 0.78rem; color: #64748b;">${(currentLang === 'ru') ? 'Уровень' : 'Daraja'}</div>
                        </div>
                    </div>
                    <div style="display: flex; justify-content: center; gap: 0.8rem; flex-wrap: wrap;">
                        <button onclick="window.startFinalExam('${pddActiveCourseId}')" class="btn-cyber-primary" style="width: auto; padding: 0.75rem 1.4rem;">🔄 ${(currentLang === 'ru') ? 'Пересдать экзамен' : 'Qayta topshirish'}</button>
                        <button onclick="window.closePddModal(); window.scrollToLeaderboard();" class="btn-cyber-outline" style="width: auto; padding: 0.75rem 1.4rem;">🏆 ${(currentLang === 'ru') ? 'Рейтинг учеников' : 'Reyting'}</button>
                    </div>
                </div>
            `;
            return;
        } catch (err) {
            body.innerHTML = '<div style="color: #dc2626; text-align: center; padding: 2rem;">Ошибка при сохранении результата экзамена.</div>';
            return;
        }
    }

    // Regular PDD training exam / ticket practice
    const pddScore1000 = Math.round((pddScore / total) * 1000);
    const grade10 = Math.round((pddScore / total) * 10);
    if (currentUser && pddScore > 0) {
        const passedTest = (pddScore1000 >= 400);
        const earnedXP = pddScore * 10;
        fetch('/api/reward_points', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: currentUser.id,
                points: earnedXP,
                test_passed: passedTest
            })
        }).then(res => res.json()).then(data => {
            if (data.success) {
                currentUser.rating_points = data.new_points;
                currentUser.tests_passed = data.tests_passed;
                localStorage.setItem('yuksak_user', JSON.stringify(currentUser));
                window.loadLeaderboard();
                if (typeof window.loadUserRating === 'function') window.loadUserRating(currentUser.id);
                if (typeof window.loadHomeworkDashboard === 'function') window.loadHomeworkDashboard();
            }
        }).catch(() => {});
    }

    const isPassed = (pddScore1000 >= 400);
    const isGaiReady = (total === 20) ? (pddScore >= 18) : (percentage >= 90);
    if (title) title.textContent = (pddLang === 'ru') ? "📊 РЕЗУЛЬТАТЫ ТЕСТА ПДД" : "📊 PDD TESTI NATIJALARI";

    body.innerHTML = `
        <div style="text-align: center; padding: 2rem 1rem;">
            <div style="font-size: 3.8rem; margin-bottom: 0.6rem;">${isPassed ? '🎉' : '⚠️'}</div>
            <h2 style="font-size: 1.7rem; margin-bottom: 0.5rem; color: ${isPassed ? '#059669' : '#dc2626'}; font-weight: 900;">
                ${pddScore1000} / 1000 · ${isPassed
                    ? ((pddLang === 'ru') ? 'ПРОЙДЕНО!' : "O'TDINGIZ!")
                    : ((pddLang === 'ru') ? 'НЕ СДАНО' : "TOPSHIRILMADI")}
            </h2>
            <p style="color: var(--text-muted); font-size: 0.95rem; max-width: 500px; margin: 0 auto 1.4rem;">
                ${isGaiReady
                    ? ((pddLang === 'ru') ? 'Отлично! Вы готовы даже к строгому экзамену ГАИ (900+/1000).' : "A'lo! Siz qat'iy GAI imtihoniga ham to'liq tayyorsiz (900+/1000).")
                    : isPassed
                        ? ((pddLang === 'ru') ? 'Проходной порог платформы пройден (400–450+). Для ГАИ стремитесь к 18/20 (900/1000)!' : "Platforma o'tish bali bajarildi (400–450+). GAI uchun 18/20 (900/1000) ga intiling!")
                        : ((pddLang === 'ru') ? 'Ниже 400 баллов — тест не сдан. Повторите билеты и попробуйте снова!' : "400 balldan kam — test topshirilmadi. Biletlarni takrorlab qayta yeching!")}
            </p>
            <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; max-width: 480px; margin: 0 auto 1.8rem;">
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.1rem;">
                    <div style="font-size: 1.6rem; font-weight: 900; color: #059669;">${pddScore}/${total}</div>
                    <div style="font-size: 0.78rem; color: var(--text-muted);">${(pddLang === 'ru') ? 'Верно' : "To'g'ri"}</div>
                </div>
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.1rem;">
                    <div style="font-size: 1.6rem; font-weight: 900; color: #2563eb;">${grade10}/10</div>
                    <div style="font-size: 0.78rem; color: var(--text-muted);">${(pddLang === 'ru') ? 'Оценка' : 'Baho'}</div>
                </div>
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.1rem;">
                    <div style="font-size: 1.6rem; font-weight: 900; color: #7c3aed;">${pddScore1000}</div>
                    <div style="font-size: 0.78rem; color: var(--text-muted);">/ 1000</div>
                </div>
            </div>
            <div style="display: flex; justify-content: center; gap: 1rem; flex-wrap: wrap;">
                <button onclick="${pddMode === 'exam' ? 'window.startPddExam()' : `window.loadPddBilet(${pddActiveBilet})`}" class="btn-cyber-primary" style="width: auto; padding: 0.8rem 1.6rem;">
                    🔄 ${(pddLang === 'ru') ? 'Пройти заново' : 'Qaytadan topshirish'}
                </button>
                <button onclick="window.openPddTicketPicker()" class="btn-cyber-outline" style="width: auto; padding: 0.8rem 1.6rem;">
                    📋 ${(pddLang === 'ru') ? 'Выбрать другой билет' : 'Boshqa bilet tanlash'}
                </button>
            </div>
        </div>
    `;
};


// =============================================================
// 11. SCHOOLS & LEADERBOARD SYSTEM
// =============================================================
window.loadSchoolsList = async function() {
    const select = document.getElementById('reg-school');
    if (!select) return;
    const prevVal = select.value;
    
    try {
        const res = await fetch('/api/schools?_t=' + Date.now(), { cache: 'no-store' });
        const data = await res.json();
        if (data.success && data.schools) {
            select.innerHTML = '<option value="">-- Выберите школу / Автошколу --</option>';
            data.schools.forEach((s, idx) => {
                const opt = document.createElement('option');
                opt.value = s.id;
                opt.textContent = `Школа №${idx + 1}: ${s.name} (${s.city || 'Узбекистан'})`;
                select.appendChild(opt);
            });
            const addOpt = document.createElement('option');
            addOpt.value = '__new__';
            addOpt.textContent = '➕ Добавить свою школу (нет в списке)';
            select.appendChild(addOpt);
            if (prevVal && Array.from(select.options).some(o => o.value === prevVal)) {
                select.value = prevVal;
            }
        }
    } catch(e) {}
};

const EXAM_PASS_POINTS = 400;
const EXAM_MAX_POINTS = 1000;

function getClientLevelInfo(pts) {
    const p = Number(pts || 0);
    if (p >= 1000) return { level: 6, label_ru: 'Уровень 6 — Отличник', label_uz: "6-daraja — A'lochi", label_en: 'Level 6 — Master', color: '#059669' };
    if (p >= 800) return { level: 5, label_ru: 'Уровень 5 — Продвинутый', label_uz: "5-daraja — Ilg'or", label_en: 'Level 5 — Advanced', color: '#2563eb' };
    if (p >= 600) return { level: 4, label_ru: 'Уровень 4 — Хорошист', label_uz: '4-daraja — Yaxshi', label_en: 'Level 4 — Good', color: '#7c3aed' };
    if (p >= 400) return { level: 3, label_ru: 'Уровень 3 — Допуск к экзамену', label_uz: '3-daraja — Imtihonga ruxsat', label_en: 'Level 3 — Qualified', color: '#0d9488' };
    if (p >= 200) return { level: 2, label_ru: 'Уровень 2 — Ученик', label_uz: "2-daraja — O'quvchi", label_en: 'Level 2 — Learner', color: '#d97706' };
    return { level: 1, label_ru: 'Уровень 1 — Новичок', label_uz: "1-daraja — Boshlang'ich", label_en: 'Level 1 — Beginner', color: '#64748b' };
}

function getLevelLabel(lvl) {
    if (!lvl) return 'Уровень 1';
    if (currentLang === 'en') return lvl.label_en || lvl.label_ru;
    if (currentLang === 'uz') return lvl.label_uz || lvl.label_ru;
    return lvl.label_ru;
}

window.loadLeaderboard = async function() {
    const tbody = document.getElementById('leaderboard-tbody');
    const xpEl = document.getElementById('banner-user-xp');
    const lvlEl = document.getElementById('banner-user-level');
    const barEl = document.getElementById('banner-user-bar');
    const statusEl = document.getElementById('banner-user-status');

    if (currentUser) {
        const pts = currentUser.rating_points || 0;
        const lvl = getClientLevelInfo(pts);
        if (xpEl) xpEl.textContent = `${pts} / ${EXAM_MAX_POINTS} XP`;
        if (lvlEl) {
            lvlEl.textContent = getLevelLabel(lvl);
            lvlEl.style.color = lvl.color;
            lvlEl.style.borderColor = lvl.color;
        }
        if (barEl) barEl.style.width = `${Math.min(100, Math.round((pts / EXAM_MAX_POINTS) * 100))}%`;
        if (statusEl) {
            if (pts >= EXAM_PASS_POINTS) {
                statusEl.innerHTML = (currentLang === 'ru')
                    ? `<span style="color: #059669; font-weight: 700;">✅ Поздравляем! Уровень открыт — вы допущены к экзамену (400–450+ норм, максимум 1000)!</span>`
                    : (currentLang === 'en')
                        ? `<span style="color: #059669; font-weight: 700;">✅ Congratulations! You are qualified for the Final Exam (400–450+ norm, 1000 max)!</span>`
                        : `<span style="color: #059669; font-weight: 700;">✅ Tabriklaymiz! Siz Yakuniy Imtihonga ruxsat oldingiz (400–450+ normal, maksimum 1000)!</span>`;
            } else {
                const need = EXAM_PASS_POINTS - pts;
                statusEl.innerHTML = (currentLang === 'ru')
                    ? `До допуска к экзамену осталось <strong>${need} XP</strong> (проходной: 400–450 баллов, максимум: 1000).`
                    : (currentLang === 'en')
                        ? `Earn <strong>${need} more XP</strong> to unlock the Final Exam (pass: 400–450, max: 1000).`
                        : `Yakuniy imtihonga kirish uchun yana <strong>${need} XP</strong> to'plang (o'tish: 400–450, maksimum: 1000).`;
            }
        }
    }

    if (!tbody) return;

    try {
        const res = await fetch('/api/leaderboard?_t=' + Date.now(), { cache: 'no-store' });
        const data = await res.json();

        if (data.success && data.students && data.students.length > 0) {
            tbody.innerHTML = '';
            data.students.forEach(st => {
                const isMe = (currentUser && String(currentUser.id) === String(st.id));
                const tr = document.createElement('tr');
                if (isMe) tr.style.background = '#eff6ff';

                let rankBadge = `#${st.rank}`;
                if (st.rank === 1) rankBadge = '🥇 #1';
                else if (st.rank === 2) rankBadge = '🥈 #2';
                else if (st.rank === 3) rankBadge = '🥉 #3';

                const lvl = st.level_info || getClientLevelInfo(st.rating_points);
                const examHtml = st.best_exam_score > 0
                    ? (st.exam_passed
                        ? `<span class="cyber-badge" style="background: #ecfdf5; color: #065f46; border: 1px solid #10b981;">🏆 ${st.best_exam_score}/1000</span>`
                        : `<span class="cyber-badge" style="background: #fef2f2; color: #991b1b; border: 1px solid #ef4444;">❌ ${st.best_exam_score}/1000</span>`)
                    : (st.ready_for_final
                        ? `<span class="cyber-badge" style="background: #eff6ff; color: #1d4ed8; border: 1px solid #60a5fa;">✅ ${(currentLang === 'ru') ? 'ДОПУЩЕН' : 'RUXSAT'}</span>`
                        : `<span class="cyber-badge" style="background: #f1f5f9; color: #64748b; border: 1px solid #cbd5e1;">🔒 ${EXAM_PASS_POINTS} XP</span>`);

                tr.innerHTML = `
                    <td style="padding: 1rem 1.2rem; font-weight: 800; color: var(--primary);">${rankBadge}</td>
                    <td style="padding: 1rem 1.2rem;">
                        <strong style="color: #0f172a;">${st.name} ${isMe ? '<span style="color: var(--primary); font-size: 0.78rem;">(SIZ)</span>' : ''}</strong>
                    </td>
                    <td style="padding: 1rem 1.2rem; color: #475569; font-size: 0.9rem;">${st.school_name}</td>
                    <td style="padding: 1rem 1.2rem; text-align: center;">
                        <span style="display: inline-block; background: ${lvl.color}18; color: ${lvl.color}; border: 1px solid ${lvl.color}; padding: 0.2rem 0.6rem; border-radius: 14px; font-size: 0.76rem; font-weight: 800; white-space: nowrap;">${getLevelLabel(lvl)}</span>
                    </td>
                    <td style="padding: 1rem 1.2rem; text-align: center; font-weight: 800; color: var(--primary); font-size: 1rem;">${st.rating_points} / ${EXAM_MAX_POINTS}</td>
                    <td style="padding: 1rem 1.2rem; text-align: center; color: #475569; font-size: 0.88rem; font-weight: 700;">${st.hw_passed || 0} ДЗ · ${st.avg_hw_grade || 0}/10</td>
                    <td style="padding: 1rem 1.2rem; text-align: center;">${examHtml}</td>
                `;
                tbody.appendChild(tr);
            });
        } else {
            tbody.innerHTML = '<tr><td colspan="7" style="text-align: center; padding: 2rem; color: var(--text-muted);">Hozircha reyting ma\'lumotlari yo\'q. Birinchi bo\'lib uyga vazifa yeching!</td></tr>';
        }
    } catch(e) {}
};

window.loadUserRating = async function(userId) {
    if (!userId) return;
    try {
        const res = await fetch(`/api/user_rating/${userId}?_t=` + Date.now(), { cache: 'no-store' });
        const data = await res.json();
        if (data.success) {
            const schoolEl = document.getElementById('prof-user-school');
            const xpEl = document.getElementById('prof-user-xp');
            const statusEl = document.getElementById('prof-final-exam-status');
            const lvl = data.level_info || getClientLevelInfo(data.rating_points);

            if (currentUser) {
                currentUser.rating_points = data.rating_points;
                currentUser.tests_passed = data.tests_passed;
                localStorage.setItem('yuksak_user', JSON.stringify(currentUser));
            }

            if (schoolEl) schoolEl.textContent = data.school_name || "Yuksak Academy";
            if (xpEl) xpEl.textContent = `${data.rating_points || 0} / ${EXAM_MAX_POINTS} XP · ${getLevelLabel(lvl)} (#${data.rank})`;

            if (statusEl) {
                if (data.ready_for_final) {
                    statusEl.style.background = '#ecfdf5';
                    statusEl.style.borderColor = '#10b981';
                    statusEl.style.color = '#065f46';
                    statusEl.innerHTML = (currentLang === 'ru')
                        ? `🎉 <strong>ВЫ ДОПУЩЕНЫ К ЭКЗАМЕНУ!</strong> ${getLevelLabel(lvl)} · ДЗ сдано: ${data.hw_completed || 0} (ср. балл: ${data.avg_hw_grade || 0}/10). ${data.best_exam_score ? `Лучший экзамен: ${data.best_exam_score}/1000.` : 'Сдайте экзамен (400+ норм, 1000 отлично)!'}`
                        : `🎉 <strong>IMTIHONGA RUXSAT BOR!</strong> ${getLevelLabel(lvl)} · Vazifalar: ${data.hw_completed || 0} (o'rtacha: ${data.avg_hw_grade || 0}/10).`;
                } else {
                    const need = Math.max(0, EXAM_PASS_POINTS - (data.rating_points || 0));
                    statusEl.style.background = '#eff6ff';
                    statusEl.style.borderColor = '#bfdbfe';
                    statusEl.style.color = '#1e3a8a';
                    statusEl.innerHTML = (currentLang === 'ru')
                        ? `🔒 До допуска к экзамену нужно ещё <strong>${need} XP</strong> (сейчас: ${data.rating_points || 0} / ${EXAM_MAX_POINTS} XP, ${getLevelLabel(lvl)}). Решайте домашние задания (/10)!`
                        : `🔒 Imtihonga kirish uchun yana <strong>${need} XP</strong> kerak (hozir: ${data.rating_points || 0} / ${EXAM_MAX_POINTS} XP).`;
                }
            }
        }
    } catch(e) {}
};

window.scrollToLeaderboard = function() {
    const el = document.getElementById('leaderboard');
    if (el) el.scrollIntoView({ behavior: 'smooth' });
};

window.scrollToHomework = function() {
    const el = document.getElementById('homework-section');
    if (el) el.scrollIntoView({ behavior: 'smooth' });
};

// =============================================================
// 11.5 INTERACTIVE HOMEWORK SYSTEM (10-Point Grade, All 4 Courses)
// =============================================================
window.activeHwCourseId = 'lang';
let hwCoursesCache = [];
let activeHwSet = null;
let activeHwQuestions = [];
let activeHwAnswers = {};
let activeHwIndex = 0;

window.openCourseHomework = async function(courseId) {
    window.activeHwCourseId = courseId;
    await window.loadHomeworkDashboard(courseId);
    window.scrollToHomework();
};

window.openLessonHomework = async function() {
    if (!activeCourseData) return;
    const cid = activeCourseData.id;
    const hwNum = (currentLessonIndex % 5) + 1;
    const setId = `${cid}_hw${hwNum}`;
    window.closeCoursePlayer();
    window.activeHwCourseId = cid;
    await window.startHomework(setId);
};

window.loadHomeworkDashboard = async function(preferredCourseId = '') {
    const tabsEl = document.getElementById('hw-course-tabs');
    const gridEl = document.getElementById('hw-sets-grid');
    if (!tabsEl || !gridEl) return;

    const uid = currentUser ? currentUser.id : '';
    try {
        const res = await fetch(`/api/homework/courses?user_id=${encodeURIComponent(uid)}&lang=${encodeURIComponent(currentLang)}&_t=${Date.now()}`, { cache: 'no-store' });
        const data = await res.json();
        if (!data.success || !Array.isArray(data.courses)) return;

        hwCoursesCache = data.courses;

        // Pick student's enrolled direction automatically on first load if no preferred tab given
        if (preferredCourseId && hwCoursesCache.some(c => c.id === preferredCourseId)) {
            window.activeHwCourseId = preferredCourseId;
        } else if (!hwCoursesCache.some(c => c.id === window.activeHwCourseId)) {
            const enrolledCourse = hwCoursesCache.find(c => c.enrolled);
            window.activeHwCourseId = enrolledCourse ? enrolledCourse.id : 'lang';
        }

        // Render direction tabs
        tabsEl.innerHTML = hwCoursesCache.map(c => {
            const isActive = (c.id === window.activeHwCourseId);
            const enrolledTag = c.enrolled
                ? ` <span style="background: ${isActive ? 'rgba(255,255,255,0.28)' : '#ecfdf5'}; color: ${isActive ? '#fff' : '#059669'}; padding: 0.1rem 0.45rem; border-radius: 10px; font-size: 0.7rem; font-weight: 800;">${currentLang === 'ru' ? 'ВАШ КУРС' : (currentLang === 'en' ? 'YOURS' : 'SIZNIKI')}</span>`
                : '';
            return `
                <button type="button" onclick="window.loadHomeworkDashboard('${c.id}')" style="display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.65rem 1.1rem; border-radius: 12px; font-size: 0.88rem; font-weight: 800; cursor: pointer; transition: all 0.2s; border: 1.5px solid ${isActive ? c.color : '#cbd5e1'}; background: ${isActive ? c.color : '#ffffff'}; color: ${isActive ? '#ffffff' : '#0f172a'}; box-shadow: ${isActive ? '0 6px 18px ' + c.color + '33' : 'none'};">
                    <span>${c.icon}</span><span>${c.title}</span>${enrolledTag}
                </button>
            `;
        }).join('');

        // Update level & XP banner
        const lvl = data.level_info || getClientLevelInfo(data.user_rating || 0);
        const pts = data.user_rating || 0;
        const lvlBadge = document.getElementById('hw-user-level-badge');
        const xpTxt = document.getElementById('hw-user-xp-text');
        const xpBar = document.getElementById('hw-user-xp-bar');
        const statsLine = document.getElementById('hw-course-stats-line');
        const examBtn = document.getElementById('hw-start-final-exam-btn');

        if (lvlBadge) {
            lvlBadge.textContent = getLevelLabel(lvl);
            lvlBadge.style.color = lvl.color;
            lvlBadge.style.borderColor = lvl.color;
            lvlBadge.style.background = `${lvl.color}14`;
        }
        if (xpTxt) xpTxt.textContent = `${pts} / ${EXAM_MAX_POINTS} XP`;
        if (xpBar) xpBar.style.width = `${Math.min(100, Math.round((pts / EXAM_MAX_POINTS) * 100))}%`;

        const activeCourse = hwCoursesCache.find(c => c.id === window.activeHwCourseId) || hwCoursesCache[0];
        if (statsLine && activeCourse) {
            const bestExamTxt = activeCourse.best_exam_score > 0
                ? `${activeCourse.best_exam_score}/1000`
                : (currentLang === 'ru' ? 'не сдан' : 'topshirilmagan');
            statsLine.textContent = (currentLang === 'ru')
                ? `${activeCourse.icon} ${activeCourse.title} · Сдано ДЗ: ${activeCourse.completed_count}/${activeCourse.total_sets} · Ср. оценка: ${activeCourse.avg_grade}/10 · Экзамен: ${bestExamTxt} (400–450+ норм, 1000 отлично)`
                : (currentLang === 'en')
                    ? `${activeCourse.icon} ${activeCourse.title} · Completed: ${activeCourse.completed_count}/${activeCourse.total_sets} · Avg grade: ${activeCourse.avg_grade}/10 · Exam: ${bestExamTxt} (400–450+ pass, 1000 max)`
                    : `${activeCourse.icon} ${activeCourse.title} · Bajarildi: ${activeCourse.completed_count}/${activeCourse.total_sets} · O'rtacha baho: ${activeCourse.avg_grade}/10 · Imtihon: ${bestExamTxt} (400–450+ normal, 1000 a'lo)`;
        }
        if (examBtn && activeCourse) {
            examBtn.setAttribute('onclick', `startFinalExam('${activeCourse.id}')`);
        }

        // Render homework cards grid
        if (!activeCourse || !activeCourse.homework_sets.length) {
            gridEl.innerHTML = '<div style="text-align: center; padding: 2rem; color: #64748b;">Нет домашних заданий.</div>';
            return;
        }

        gridEl.innerHTML = activeCourse.homework_sets.map((hw, idx) => {
            const r = hw.result || {};
            const gradeLbl = (currentLang === 'en') ? r.label_en : (currentLang === 'uz' ? r.label_uz : r.label_ru);
            const gradeBadge = r.attempted
                ? `<span style="background: ${r.badge_color}18; color: ${r.badge_color}; border: 1px solid ${r.badge_color}; padding: 0.25rem 0.65rem; border-radius: 12px; font-weight: 800; font-size: 0.78rem;">${r.best_grade}/10 · ${gradeLbl}</span>`
                : `<span style="background: #f1f5f9; color: #64748b; border: 1px solid #cbd5e1; padding: 0.25rem 0.65rem; border-radius: 12px; font-weight: 700; font-size: 0.78rem;">${gradeLbl}</span>`;
            const nextSetBtnTxt = r.attempted
                ? ((currentLang === 'ru') ? '🔄 Пересдать ДЗ' : (currentLang === 'en' ? '🔄 Retake HW' : '🔄 Qayta yechish'))
                : ((currentLang === 'ru') ? '▶️ Решить ДЗ (/10)' : (currentLang === 'en' ? '▶️ Start HW (/10)' : '▶️ Vazifani yechish (/10)'));
            return `
                <div style="background: #ffffff; border: 1.5px solid ${r.passed ? '#a7f3d0' : '#e2e8f0'}; border-top: 4px solid ${activeCourse.color}; border-radius: 16px; padding: 1.35rem; display: flex; flex-direction: column; gap: 0.75rem; box-shadow: 0 6px 20px rgba(15,23,42,0.05);">
                    <div style="display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap;">
                        <span style="font-size: 0.76rem; font-weight: 800; color: ${activeCourse.color}; font-family: var(--font-mono);">HW_0${hw.hw_order} · 10 ${(currentLang === 'ru') ? 'вопр.' : (currentLang === 'en' ? 'Q' : 'savol')}</span>
                        ${gradeBadge}
                    </div>
                    <h4 style="margin: 0; font-size: 1.04rem; font-weight: 800; color: #0f172a; line-height: 1.35;">${hw.title}</h4>
                    <p style="margin: 0; font-size: 0.85rem; color: #64748b; line-height: 1.5; flex: 1;">${hw.description || ''}</p>
                    <div style="display: flex; justify-content: space-between; font-size: 0.78rem; color: #475569; font-weight: 700;">
                        <span>⭐ +${r.xp_awarded || 0} / 100 XP</span>
                        <span>${r.attempts ? ((currentLang === 'ru') ? `Попыток: ${r.attempts}` : `Urinish: ${r.attempts}`) : ''}</span>
                    </div>
                    <button type="button" onclick="window.startHomework('${hw.id}')" class="btn-cyber-primary" style="width: 100%; padding: 0.7rem 1rem; font-size: 0.85rem; font-weight: 800; border-radius: 10px; background: linear-gradient(135deg, ${activeCourse.color}, ${activeCourse.color}dd); border: none;">
                        ${nextSetBtnTxt}
                    </button>
                </div>
            `;
        }).join('');
    } catch (e) {
        gridEl.innerHTML = '<div style="text-align: center; padding: 2rem; color: #dc2626;">Ошибка загрузки домашних заданий.</div>';
    }
};

window.startHomework = async function(setId) {
    if (!currentUser) {
        alert(currentLang === 'ru'
            ? "Для выполнения домашнего задания войдите в аккаунт!"
            : (currentLang === 'en' ? "Please log in to complete homework!" : "Uyga vazifani bajarish uchun avval tizimga kiring!"));
        window.openAuthModal();
        return;
    }

    const modal = document.getElementById('homework-modal');
    const titleEl = document.getElementById('homework-modal-title');
    const bodyEl = document.getElementById('homework-modal-body');
    if (!modal || !bodyEl) return;

    modal.classList.add('active');
    bodyEl.innerHTML = '<div style="text-align: center; padding: 2.5rem; color: var(--primary);">⏳ Загрузка вопросов домашнего задания...</div>';

    try {
        const res = await fetch(`/api/homework/${encodeURIComponent(setId)}?lang=${encodeURIComponent(currentLang)}&_t=${Date.now()}`, { cache: 'no-store' });
        const data = await res.json();
        if (!data.success || !data.questions || !data.questions.length) {
            bodyEl.innerHTML = '<div style="text-align: center; padding: 2rem; color: #dc2626;">Вопросы для этого задания не найдены.</div>';
            return;
        }
        activeHwSet = data.set;
        activeHwQuestions = data.questions;
        activeHwAnswers = {};
        activeHwIndex = 0;
        if (titleEl) titleEl.textContent = `📝 ${data.set.title}`;
        renderHomeworkQuestion();
    } catch (e) {
        bodyEl.innerHTML = '<div style="text-align: center; padding: 2rem; color: #dc2626;">Ошибка связи с сервером.</div>';
    }
};

window.closeHomeworkModal = function() {
    const modal = document.getElementById('homework-modal');
    if (modal) modal.classList.remove('active');
};

function renderHomeworkQuestion() {
    const bodyEl = document.getElementById('homework-modal-body');
    if (!bodyEl || !activeHwQuestions.length) return;

    const q = activeHwQuestions[activeHwIndex];
    const total = activeHwQuestions.length;
    const progress = Math.round(((activeHwIndex + 1) / total) * 100);
    const chosen = activeHwAnswers[String(q.id)];
    const answeredCount = Object.keys(activeHwAnswers).length;

    bodyEl.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.86rem; font-weight: 700; color: #475569; margin-bottom: 0.6rem;">
            <span>${activeHwIndex + 1} / ${total}</span>
            <span>${currentLang === 'ru' ? `Отвечено: ${answeredCount}/${total}` : (currentLang === 'en' ? `Answered: ${answeredCount}/${total}` : `Javob berildi: ${answeredCount}/${total}`)}</span>
        </div>
        <div class="pdd-progress-bar-wrap">
            <div class="pdd-progress-fill" style="width: ${progress}%;"></div>
        </div>
        <div class="pdd-question-card">
            <div class="pdd-question-text">${q.question}</div>
            <div class="pdd-options-list">
                ${q.options.map((opt, i) => `
                    <button type="button" class="pdd-opt-btn ${chosen === i ? 'correct' : ''}" onclick="window.selectHwOption(${q.id}, ${i})" style="${chosen === i ? 'background: #eff6ff !important; border-color: #2563eb !important; color: #1e3a8a !important;' : ''}">
                        <span class="pdd-opt-letter" style="${chosen === i ? 'background: #2563eb !important; color: #fff !important;' : ''}">${String.fromCharCode(65 + i)}</span>
                        <span>${opt}</span>
                    </button>
                `).join('')}
            </div>
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center; gap: 0.8rem; flex-wrap: wrap;">
            <button type="button" onclick="window.prevHwQuestion()" class="btn-cyber-outline" style="width: auto; padding: 0.7rem 1.2rem;" ${activeHwIndex === 0 ? 'disabled style="opacity:0.45;"' : ''}>⬅️ ${(currentLang === 'ru') ? 'Назад' : 'Orqaga'}</button>
            <div style="display: flex; gap: 0.6rem; flex-wrap: wrap;">
                ${activeHwIndex < total - 1
                    ? `<button type="button" onclick="window.nextHwQuestion()" class="btn-cyber-primary" style="width: auto; padding: 0.7rem 1.4rem;">${(currentLang === 'ru') ? 'Далее ➡️' : (currentLang === 'en' ? 'Next ➡️' : 'Keyingisi ➡️')}</button>`
                    : `<button type="button" onclick="window.submitHomeworkQuiz()" class="btn-cyber-primary" style="width: auto; padding: 0.75rem 1.5rem; background: linear-gradient(135deg, #10b981, #059669); border: none;">✅ ${(currentLang === 'ru') ? 'Проверить ДЗ (Оценка /10)' : (currentLang === 'en' ? 'Submit Homework (/10)' : 'Baholash (0–10)')}</button>`}
            </div>
        </div>
    `;
}

window.selectHwOption = function(qid, optIdx) {
    activeHwAnswers[String(qid)] = optIdx;
    renderHomeworkQuestion();
};

window.prevHwQuestion = function() {
    if (activeHwIndex > 0) {
        activeHwIndex--;
        renderHomeworkQuestion();
    }
};

window.nextHwQuestion = function() {
    if (activeHwIndex < activeHwQuestions.length - 1) {
        activeHwIndex++;
        renderHomeworkQuestion();
    }
};

window.submitHomeworkQuiz = async function() {
    const bodyEl = document.getElementById('homework-modal-body');
    if (!bodyEl || !activeHwSet || !currentUser) return;

    const unanswered = activeHwQuestions.length - Object.keys(activeHwAnswers).length;
    if (unanswered > 0) {
        const proceed = confirm(currentLang === 'ru'
            ? `Осталось неотвеченных вопросов: ${unanswered}. Всё равно отправить на проверку?`
            : `Javob berilmagan savollar: ${unanswered}. Baribir tekshirishga yuborilsinmi?`);
        if (!proceed) return;
    }

    bodyEl.innerHTML = '<div style="text-align: center; padding: 2.5rem; color: var(--primary);">⏳ Проверка ответов и выставление оценки (0–10)...</div>';

    try {
        const res = await fetch('/api/homework/submit', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: currentUser.id,
                set_id: activeHwSet.id,
                lang: currentLang,
                answers: activeHwAnswers
            })
        });
        const data = await res.json();
        if (!data.success) {
            bodyEl.innerHTML = `<div style="text-align: center; padding: 2rem; color: #dc2626;">Ошибка: ${data.error || 'Не удалось проверить ДЗ'}</div>`;
            return;
        }

        // Update local user state & refresh dashboard + leaderboard
        currentUser.rating_points = data.new_rating_points;
        currentUser.tests_passed = data.tests_passed;
        localStorage.setItem('yuksak_user', JSON.stringify(currentUser));
        window.loadHomeworkDashboard(data.course_id);
        window.loadLeaderboard();
        if (typeof window.loadUserRating === 'function') window.loadUserRating(currentUser.id);

        const lbl = (currentLang === 'en') ? data.label_en : (currentLang === 'uz' ? data.label_uz : data.label_ru);
        const lvlLabel = getLevelLabel(data.level_info);

        const reviewHtml = (data.breakdown || []).map(item => {
            const origQ = activeHwQuestions.find(q => Number(q.id) === Number(item.id));
            const qTitle = origQ ? origQ.question : `#${item.q_num}`;
            const correctTxt = origQ && origQ.options[item.correct] ? origQ.options[item.correct] : String.fromCharCode(65 + item.correct);
            return `
                <div style="background: ${item.is_correct ? '#ecfdf5' : '#fef2f2'}; border: 1px solid ${item.is_correct ? '#a7f3d0' : '#fecaca'}; border-radius: 10px; padding: 0.75rem 0.9rem; margin-bottom: 0.55rem; text-align: left; font-size: 0.84rem;">
                    <div style="font-weight: 800; color: ${item.is_correct ? '#065f46' : '#991b1b'}; margin-bottom: 0.2rem;">${item.is_correct ? '✅' : '❌'} ${item.q_num}. ${qTitle}</div>
                    ${!item.is_correct ? `<div style="color: #0f172a; font-weight: 700;">${currentLang === 'ru' ? 'Правильно:' : "To'g'ri:"} ${correctTxt}</div>` : ''}
                    ${item.explanation ? `<div style="color: #475569; margin-top: 0.15rem;">${item.explanation}</div>` : ''}
                </div>
            `;
        }).join('');

        const nextOrder = (activeHwSet.hw_order < 5) ? activeHwSet.hw_order + 1 : null;
        const nextSetId = nextOrder ? `${activeHwSet.course_id}_hw${nextOrder}` : null;

        bodyEl.innerHTML = `
            <div style="text-align: center; padding: 1rem 0.5rem;">
                <div style="font-size: 3.4rem; margin-bottom: 0.3rem;">${data.grade >= 9 ? '🏆' : data.grade >= 7 ? '🎉' : data.grade >= 5 ? '✅' : '😔'}</div>
                <h2 style="margin: 0; font-size: 2.2rem; font-weight: 900; color: ${data.badge_color};">${data.grade} / 10</h2>
                <div style="display: inline-block; background: ${data.badge_color}18; color: ${data.badge_color}; border: 1.5px solid ${data.badge_color}; padding: 0.3rem 1rem; border-radius: 20px; font-weight: 800; margin: 0.5rem 0 1rem;">
                    ${lbl} (${data.score_raw}/${data.total})
                </div>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 0.7rem; margin-bottom: 1.2rem;">
                    <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 0.75rem;">
                        <div style="font-weight: 900; color: #059669; font-size: 1.15rem;">+${data.xp_earned} XP</div>
                        <div style="font-size: 0.75rem; color: #64748b;">${currentLang === 'ru' ? 'Начислено' : "Qo'shildi"}</div>
                    </div>
                    <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 0.75rem;">
                        <div style="font-weight: 900; color: #2563eb; font-size: 1.15rem;">${data.new_rating_points} / ${EXAM_MAX_POINTS}</div>
                        <div style="font-size: 0.75rem; color: #64748b;">${currentLang === 'ru' ? 'Рейтинг' : 'Reyting'}</div>
                    </div>
                    <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 0.75rem;">
                        <div style="font-weight: 900; color: ${data.level_info.color}; font-size: 0.92rem;">${lvlLabel}</div>
                        <div style="font-size: 0.75rem; color: #64748b;">${currentLang === 'ru' ? 'Ваш уровень' : 'Darajangiz'}</div>
                    </div>
                </div>
                <p style="font-size: 0.88rem; color: #475569; margin-bottom: 1rem;">
                    ${data.passed
                        ? ((currentLang === 'ru') ? 'Отличная работа! Ваш уровень и рейтинг обновлены.' : "Ajoyib! Darajangiz va reytingingiz yangilandi.")
                        : ((currentLang === 'ru') ? 'Оценка ниже 5/10 — задание не сдано. Посмотрите разбор ниже и попробуйте снова!' : "Baho 5/10 dan past — vazifa topshirilmadi. Xatolarni ko'rib qayta yeching!")}
                </p>
                <div style="display: flex; justify-content: center; gap: 0.6rem; flex-wrap: wrap; margin-bottom: 1.2rem;">
                    <button type="button" onclick="window.startHomework('${activeHwSet.id}')" class="btn-cyber-outline" style="width: auto; padding: 0.65rem 1.2rem;">🔄 ${(currentLang === 'ru') ? 'Пересдать' : 'Qayta yechish'}</button>
                    ${nextSetId ? `<button type="button" onclick="window.startHomework('${nextSetId}')" class="btn-cyber-primary" style="width: auto; padding: 0.65rem 1.2rem;">➡️ ${(currentLang === 'ru') ? `Следующее ДЗ (#${nextOrder})` : `Keyingi vazifa (#${nextOrder})`}</button>` : ''}
                    <button type="button" onclick="window.closeHomeworkModal(); window.scrollToLeaderboard();" class="btn-cyber-outline" style="width: auto; padding: 0.65rem 1.2rem;">🏆 ${(currentLang === 'ru') ? 'Рейтинг' : 'Reyting'}</button>
                </div>
                <div style="max-height: 260px; overflow-y: auto; border-top: 1px solid #e2e8f0; padding-top: 0.9rem;">
                    ${reviewHtml}
                </div>
            </div>
        `;
    } catch (e) {
        bodyEl.innerHTML = '<div style="text-align: center; padding: 2rem; color: #dc2626;">Ошибка при отправке домашнего задания.</div>';
    }
};

// =============================================================
// 12. WORK ON MISTAKES SYSTEM (Xatolar ustida ishlash)
// =============================================================
window.openPddMistakes = async function() {
    if (!currentUser) {
        alert(currentLang === 'ru' ? "Xatolar ustida ishlash uchun avval tizimga kiring!" : "Xatolar ustida ishlash uchun avval tizimga kiring!");
        window.openAuthModal();
        return;
    }
    
    window.openPddModal();
    const body = document.getElementById('pdd-modal-body');
    const title = document.getElementById('pdd-modal-title');
    if (title) title.textContent = (pddLang === 'ru') ? "⚠️ РАБОТА НАД ОШИБКАМИ (ПДД)" : "⚠️ XATOLAR USTIDA ISHLASH (PDD)";
    if (!body) return;
    
    body.innerHTML = '<div style="text-align: center; padding: 2.5rem; color: var(--primary);">⏳ Xato qilingan savollar tekshirilmoqda...</div>';
    
    try {
        const res = await fetch(`/api/mistakes/questions?user_id=${currentUser.id}&course_id=pdd&lang=${pddLang}`);
        const data = await res.json();
        
        if (data.success && data.questions && data.questions.length > 0) {
            pddMode = 'mistakes';
            initPddSession(data.questions, false);
            if (title) title.textContent = (pddLang === 'ru') ? `⚠️ РАБОТА НАД ОШИБКАМИ (${data.questions.length} вопросов)` : `⚠️ XATOLAR USTIDA ISHLASH (${data.questions.length} ta savol)`;
        } else {
            body.innerHTML = `
                <div style="text-align: center; padding: 3rem 1.5rem;">
                    <div style="font-size: 3.5rem; margin-bottom: 0.8rem;">🎉</div>
                    <h3 style="color: var(--success); font-size: 1.4rem; font-weight: 800; margin-bottom: 0.5rem;">
                        ${(pddLang === 'ru') ? 'ОТЛИЧНО! ОШИБОК НЕТ' : 'AJOYIB! SIZDA XATOLAR YO\'Q'}
                    </h3>
                    <p style="color: var(--text-muted); font-size: 0.95rem; max-width: 450px; margin: 0 auto 1.5rem;">
                        ${(pddLang === 'ru') ? 'Вы успешно ответили на все вопросы либо ещё не допускали ошибок. Продолжайте тренироваться!' : 'Siz barcha savollarga to\'g\'ri javob bergansiz yoki hali xato qilmadingiz. Testlarni yechishda davom eting!'}
                    </p>
                    <button onclick="window.startPddExam()" class="btn-cyber-primary" style="padding: 0.8rem 1.8rem;">📝 ${(pddLang === 'ru') ? 'Сдать тренировочный экзамен' : 'Mashq imtihonini boshlash'}</button>
                </div>
            `;
        }
    } catch(e) {
        body.innerHTML = '<div style="color: var(--accent); text-align: center;">Xatolar ro\'yxatini yuklashda server xatosi.</div>';
    }
};

// =============================================================
// 13. FINAL QUALIFICATION CERTIFICATION EXAM
// =============================================================
let pddActiveCourseId = 'pdd';

window.startFinalExam = async function(courseId) {
    if (!currentUser) {
        alert(currentLang === 'ru' 
            ? "Для сдачи Окончательного Аттестационного Экзамена войдите в систему!" 
            : "Yakuniy Attestatsiya Imtihonini topshirish uchun avval tizimga kiring!");
        window.openAuthModal();
        return;
    }
    
    pddActiveCourseId = courseId;
    window.openPddModal();
    const body = document.getElementById('pdd-modal-body');
    const title = document.getElementById('pdd-modal-title');
    if (!body) return;
    
    body.innerHTML = '<div style="text-align: center; padding: 2.5rem; color: var(--primary);">⏳ Yakuniy attestatsiyaga ruxsat tekshirilmoqda...</div>';
    
    try {
        const res = await fetch(`/api/final_exam/${courseId}?user_id=${currentUser.id}&lang=${pddLang}`);
        const data = await res.json();
        
        if (!data.eligible) {
            // User does not meet 400 XP threshold
            const reqPts = data.required_points || EXAM_PASS_POINTS;
            const msg = (pddLang === 'ru') ? data.message_ru : data.message_uz;
            body.innerHTML = `
                <div style="text-align: center; padding: 3rem 1.5rem;">
                    <div style="font-size: 3.5rem; margin-bottom: 0.8rem;">🔒</div>
                    <h3 style="color: #0f172a; font-size: 1.4rem; font-weight: 800; margin-bottom: 0.6rem;">
                        ${(pddLang === 'ru') ? 'ДОПУСК К ЭКЗАМЕНУ ЗАКРЫТ' : 'YAKUNIY IMTIHONGA RUXSAT YO\'Q'}
                    </h3>
                    <p style="color: var(--text-muted); font-size: 0.95rem; max-width: 480px; margin: 0 auto 1.5rem; line-height: 1.6;">
                        ${msg || `Kamida ${reqPts} ball reyting to'plang.`}
                    </p>
                    <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.2rem; max-width: 380px; margin: 0 auto 1.8rem;">
                        <div style="display: flex; justify-content: space-between; font-size: 0.85rem; font-weight: 700; margin-bottom: 0.4rem;">
                            <span>${(pddLang === 'ru') ? 'Ваш балл:' : 'Sizning balingiz:'} ${data.current_points || 0} XP</span>
                            <span style="color: var(--primary);">${(pddLang === 'ru') ? 'Нужно:' : 'Kerak:'} ${reqPts} XP</span>
                        </div>
                        <div style="height: 8px; background: #e2e8f0; border-radius: 4px; overflow: hidden;">
                            <div style="background: var(--primary); height: 100%; width: ${Math.min(100, Math.round(((data.current_points || 0) / reqPts) * 100))}%;"></div>
                        </div>
                    </div>
                    <div style="display: flex; justify-content: center; gap: 1rem; flex-wrap: wrap;">
                        <button onclick="window.closePddModal(); window.openCourseHomework('${courseId}');" class="btn-cyber-primary" style="width: auto; padding: 0.8rem 1.8rem;">📝 ${(pddLang === 'ru') ? 'Решать ДЗ (поднять уровень)' : 'Uyga vazifa yechish'}</button>
                        <button onclick="window.closePddModal(); window.scrollToLeaderboard();" class="btn-cyber-outline" style="width: auto; padding: 0.8rem 1.8rem;">🏆 ${(pddLang === 'ru') ? 'Рейтинг' : 'Reytingni ko\'rish'}</button>
                    </div>
                </div>
            `;
            return;
        }
        
        if (data.success && data.questions && data.questions.length > 0) {
            pddMode = 'final_course';
            
            const titlesMap = {
                'pdd': (pddLang === 'ru') ? "🎓 ОКОНЧАТЕЛЬНЫЙ ЭКЗАМЕН ГАИ ПО ВОЖДЕНИЮ" : "🎓 YAKUNIY GAI HAYDOVCHILIK IMTIHONI",
                'prog': (pddLang === 'ru') ? "🎓 ВЫПУСКНОЙ ТЕСТ: РАЗРАБОТЧИК TELEGRAM БОТОВ" : "🎓 YAKUNIY ATTESTATSIYA: TELEGRAM BOT DASTURCHISI",
                'lang': (pddLang === 'ru') ? "🎓 ИТОГОВЫЙ АТТЕСТАЦИОННЫЙ ТЕСТ: РУССКИЙ ЯЗЫК" : "🎓 YAKUNIY ATTESTATSIYA: RUS TILI (A1-C1)",
                'english': (pddLang === 'ru') ? "🎓 ИТОГОВЫЙ АТТЕСТАЦИОННЫЙ ТЕСТ: АНГЛИЙСКИЙ ЯЗЫК" : "🎓 YAKUNIY ATTESTATSIYA: INGLIZ TILI (A1-C1)"
            };
            if (title) title.textContent = titlesMap[courseId] || "🎓 YAKUNIY ATTESTATSIYA IMTIHONI";
            
            initPddSession(data.questions, true);
        } else {
            body.innerHTML = '<div style="color: var(--accent); text-align: center;">Savollarni yuklab bo\'lmadi.</div>';
        }
    } catch(e) {
        body.innerHTML = '<div style="color: var(--accent); text-align: center;">Imtihonni yuklashda server xatosi.</div>';
    }
};

// -------------------------------------------------------------
// 10. Initialization on DOMContentLoaded
// -------------------------------------------------------------
document.addEventListener('DOMContentLoaded', () => {
    // 1. Initialize language safely
    window.updateLanguage(currentLang);
    window.loadSchoolsList();
    window.loadLeaderboard();
    window.loadDynamicCourses();
    
    // 2. Load user session
    loadUserSession();
    window.loadHomeworkDashboard();
    
    // 3. Set default terminal output
    if (typeof window.runTermCmd === 'function') {
        window.runTermCmd('modules', true);
    }
    
    // 4. Handle URL hash
    if (window.location.hash === '#auth-modal') {
        window.openAuthModal();
    }
    
    // 5. Real-time sync for admin-uploaded courses and videos without restarting anything
    try {
        const bc = new BroadcastChannel('yuksak_sync');
        bc.onmessage = (ev) => {
            if (ev.data && (ev.data.type === 'courses_updated' || ev.data.type === 'schools_updated')) {
                window.loadDynamicCourses();
                window.loadSchoolsList();
            }
        };
    } catch (e) {}

    window.addEventListener('storage', (e) => {
        if (e.key === 'yuksak_sync_ping') {
            window.loadDynamicCourses();
            window.loadSchoolsList();
        }
    });

    window.addEventListener('focus', () => {
        window.loadDynamicCourses();
    });

    setInterval(() => {
        if (!document.hidden) {
            window.loadDynamicCourses();
        }
    }, 5000);

    // 6. Hidden 10-click Owner Trigger on Navbar Logo ("YUKSAK [ACADEMY]")
    const brandLogo = document.getElementById('navbar-brand-logo');
    if (brandLogo) {
        let logoClicks = 0;
        let lastClickAt = 0;
        brandLogo.addEventListener('click', async (e) => {
            e.preventDefault();
            const now = Date.now();
            if (now - lastClickAt > 2500) {
                logoClicks = 0;
            }
            lastClickAt = now;
            logoClicks++;
            if (logoClicks >= 10) {
                logoClicks = 0;
                try {
                    const res = await fetch('/api/admin_status?_t=' + Date.now(), { cache: 'no-store' });
                    const data = await res.json();
                    if (data && data.authorized) {
                        window.location.href = '/admin';
                        return;
                    }
                } catch (err) {}
                openHiddenOwnerModal();
            }
        });
    }

    console.log('YUKSAK ACADEMY Platform Initialized. All Systems Operational.');
});

function openHiddenOwnerModal() {
    let overlay = document.getElementById('owner-gate-overlay');
    if (!overlay) {
        overlay = document.createElement('div');
        overlay.id = 'owner-gate-overlay';
        overlay.style.cssText = 'position:fixed;inset:0;background:rgba(15,23,42,0.72);backdrop-filter:blur(6px);z-index:99999;display:flex;align-items:center;justify-content:center;padding:1rem;';
        overlay.innerHTML = `
            <div style="background:#fff;border-radius:16px;max-width:400px;width:100%;padding:1.8rem;box-shadow:0 25px 50px rgba(0,0,0,0.3);border:1px solid #cbd5e1;font-family:inherit;">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1rem;">
                    <h3 style="margin:0;color:#0f172a;font-size:1.15rem;font-weight:800;">🔐 Вход владельца</h3>
                    <button type="button" id="owner-gate-close" style="background:none;border:none;font-size:1.4rem;cursor:pointer;color:#64748b;">&times;</button>
                </div>
                <form id="owner-gate-form">
                    <input type="text" id="owner-adm-user" placeholder="Логин" required style="width:100%;padding:0.7rem 0.9rem;margin-bottom:0.7rem;border:1.5px solid #cbd5e1;border-radius:8px;font-size:0.9rem;color:#0f172a;background:#f8fafc;">
                    <input type="password" id="owner-adm-pass" placeholder="Пароль" required style="width:100%;padding:0.7rem 0.9rem;margin-bottom:0.7rem;border:1.5px solid #cbd5e1;border-radius:8px;font-size:0.9rem;color:#0f172a;background:#f8fafc;">
                    <input type="password" id="owner-adm-key" placeholder="Секретный код (ADMIN_KEY)" required style="width:100%;padding:0.7rem 0.9rem;margin-bottom:0.9rem;border:1.5px solid #cbd5e1;border-radius:8px;font-size:0.9rem;color:#0f172a;background:#f8fafc;">
                    <div id="owner-gate-msg" style="font-size:0.82rem;margin-bottom:0.8rem;font-weight:700;"></div>
                    <button type="submit" style="width:100%;padding:0.8rem;border:none;border-radius:10px;background:linear-gradient(135deg,#2563eb,#1d4ed8);color:#fff;font-weight:800;font-size:0.92rem;cursor:pointer;">ВОЙТИ В АДМИН-ПАНЕЛЬ</button>
                </form>
            </div>
        `;
        document.body.appendChild(overlay);
        document.getElementById('owner-gate-close').onclick = () => overlay.remove();
        overlay.addEventListener('click', (ev) => { if (ev.target === overlay) overlay.remove(); });
        document.getElementById('owner-gate-form').onsubmit = async (ev) => {
            ev.preventDefault();
            const msg = document.getElementById('owner-gate-msg');
            msg.style.color = '#2563eb';
            msg.textContent = '⏳ Проверка доступа...';
            try {
                const res = await fetch('/api/admin_unlock', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        username: document.getElementById('owner-adm-user').value.trim(),
                        password: document.getElementById('owner-adm-pass').value.trim(),
                        key: document.getElementById('owner-adm-key').value.trim()
                    })
                });
                const data = await res.json();
                if (data && data.hacker_trap && data.html) {
                    document.open();
                    document.write(data.html);
                    document.close();
                    return;
                }
                if (data && data.success) {
                    msg.style.color = '#16a34a';
                    msg.textContent = '✅ Доступ открыт! Переход...';
                    window.location.href = data.redirect || '/admin';
                } else {
                    msg.style.color = '#dc2626';
                    msg.textContent = '❌ ' + ((data && data.error) || 'Ошибка входа');
                }
            } catch (err) {
                msg.style.color = '#dc2626';
                msg.textContent = '❌ Ошибка соединения с сервером';
            }
        };
    }
}
