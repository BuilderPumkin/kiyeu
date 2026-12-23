const STORAGE_KEY = 'thiep_tarot_k28_guestbook_v1';

function loadLocalEntries() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function saveLocalEntries(entries) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(entries));
  } catch {}
}

function mergeEntries(remote, local) {
  const seen = new Set();
  const merged = [];
  const all = [...(Array.isArray(remote) ? remote : []), ...(Array.isArray(local) ? local : [])];
  for (const item of all) {
    if (!item || !item.name) continue;
    const key = `${String(item.name).trim().toLowerCase()}|${item.timestamp || ''}`;
    if (seen.has(key)) continue;
    seen.add(key);
    merged.push({
      name: String(item.name).trim(),
      attending: item.attending || 'yes',
      guests: Number(item.guests) || 1,
      wish: item.wish ? String(item.wish).trim() : '',
      timestamp: item.timestamp || '',
    });
  }
  merged.sort((a, b) => String(b.timestamp).localeCompare(String(a.timestamp)));
  return merged.slice(0, 80);
}

/**
 * Shared RSVP & Google Sheets Webhook Manager (Zero dev-debug leakage in UI)
 */
export function createRsvpService(rsvpConfig, { onGuestSubmitted, onViewVip, animeFx, initialGuestName = '' }) {
  const webhookUrl = (rsvpConfig?.webhookUrl || '').trim();
  let entries = loadLocalEntries();
  let syncState = webhookUrl ? 'syncing' : 'local';
  let instanceSeq = 0;

  if (!webhookUrl) {
    console.info('[RSVP] Running in local guestbook mode. Set rsvp.webhookUrl in public/data/invitation.json for Google Sheets sync.');
  }

  async function pullRemote() {
    if (!webhookUrl) return entries;
    const ac = typeof AbortController !== 'undefined' ? new AbortController() : null;
    const tid = ac ? window.setTimeout(() => ac.abort(), 7000) : null;
    try {
      const res = await fetch(webhookUrl, { method: 'GET', signal: ac?.signal });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const payload = await res.json();
      const list = Array.isArray(payload) ? payload : payload?.entries;
      if (Array.isArray(list)) {
        entries = mergeEntries(list, loadLocalEntries());
        saveLocalEntries(entries);
        syncState = 'connected';
      }
    } catch {
      syncState = 'offline-fallback';
    } finally {
      if (tid) window.clearTimeout(tid);
    }
    return entries;
  }

  async function submitRsvp(formValues) {
    const attendingVal = formValues.attending || 'yes';
    const entry = {
      name: formValues.name.trim(),
      attending: attendingVal,
      guests: attendingVal === 'no' ? 0 : Math.max(1, Math.min(10, Number(formValues.guests) || 1)),
      wish: (formValues.wish || '').trim(),
      cardRank: 'A3K28',
      timestamp: new Date().toISOString(),
    };

    let syncedRemote = false;
    if (webhookUrl) {
      try {
        const res = await fetch(webhookUrl, {
          method: 'POST',
          headers: { 'Content-Type': 'text/plain;charset=utf-8' },
          body: JSON.stringify(entry),
        });
        if (res.ok) syncedRemote = true;
      } catch (err) {
        console.warn('RSVP webhook failed, saved locally:', err);
      }
    }

    entries = mergeEntries([entry], loadLocalEntries());
    saveLocalEntries(entries);
    animeFx?.triggerCelebrationBurst();
    onGuestSubmitted?.(entry);

    return { entry, syncedRemote, hasWebhook: Boolean(webhookUrl) };
  }

  function mountRsvpSection(containerEl) {
    if (!containerEl) return;
    const uid = `rsvp-${++instanceSeq}`;

    const layout = document.createElement('div');
    layout.className = 'rsvp-layout';

    const form = document.createElement('form');
    form.className = 'rsvp-form';
    form.noValidate = true;
    form.innerHTML = `
      <div class="form-field">
        <label for="${uid}-name" class="form-label">Họ và tên của bạn <span aria-hidden="true">*</span></label>
        <input id="${uid}-name" name="name" type="text" class="form-input" autocomplete="name" placeholder="Ví dụ: Trần Gia Huy" required aria-describedby="${uid}-err" />
        <p id="${uid}-err" class="form-error" role="alert" hidden>
          <span aria-hidden="true">!</span>
          <span class="error-text"></span>
        </p>
      </div>
      <div class="form-field">
        <span class="form-label" id="${uid}-status-lbl">Trạng thái tham dự <span aria-hidden="true">*</span></span>
        <div class="radio-group" role="radiogroup" aria-labelledby="${uid}-status-lbl">
          <label class="radio-card" data-cursor-lock>
            <input type="radio" name="attending" value="yes" checked />
            <span>Chắc chắn có mặt</span>
          </label>
          <label class="radio-card" data-cursor-lock>
            <input type="radio" name="attending" value="maybe" />
            <span>Cố gắng thu xếp</span>
          </label>
          <label class="radio-card" data-cursor-lock>
            <input type="radio" name="attending" value="no" />
            <span>Gửi lời chúc từ xa</span>
          </label>
        </div>
      </div>
      <div class="form-field form-field--guests">
        <label for="${uid}-guests" class="form-label">Đi cùng mấy người?</label>
        <select id="${uid}-guests" name="guests" class="form-input">
          <option value="1">1 người (Chỉ mình tôi)</option>
          <option value="2">2 người</option>
          <option value="3">3 người</option>
          <option value="4">4 người</option>
        </select>
      </div>
      <div class="form-field">
        <label for="${uid}-wish" class="form-label">Lời nhắn gửi Thành Hưng</label>
        <textarea id="${uid}-wish" name="wish" rows="3" class="form-input form-textarea" placeholder="Chúc mừng tốt nghiệp! Hẹn gặp tại sân trường nhé…"></textarea>
      </div>
      <div class="form-feedback js-rsvp-feedback" role="status" aria-live="polite" hidden></div>
      <button type="submit" class="btn btn--primary btn--full js-rsvp-submit" data-cursor-lock>
        <span>Gửi xác nhận tham dự</span>
      </button>
    `;

    const gbBox = document.createElement('aside');
    gbBox.className = 'guestbook-box';
    gbBox.innerHTML = `
      <div class="guestbook-head">
        <strong style="font-family:var(--font-display);font-size:1.25rem;color:var(--ink-primary);">Sổ Lưu Bút</strong>
        <span class="progress-pill js-gb-count">0 lời nhắn</span>
      </div>
      <div class="guestbook-empty js-gb-empty">Chưa có lời nhắn nào. Hãy mở bát đầu tiên nhé!</div>
      <ul class="guestbook-list js-gb-list"></ul>
    `;

    const renderList = () => {
      const countEl = gbBox.querySelector('.js-gb-count');
      const emptyEl = gbBox.querySelector('.js-gb-empty');
      const listEl = gbBox.querySelector('.js-gb-list');
      if (countEl) countEl.textContent = `${entries.length} lời nhắn`;
      if (!listEl) return;
      listEl.innerHTML = '';
      if (entries.length === 0) {
        if (emptyEl) emptyEl.hidden = false;
        return;
      }
      if (emptyEl) emptyEl.hidden = true;
      const map = { yes: 'Có mặt', maybe: 'Dự kiến', no: 'Gửi chúc' };
      for (const item of entries) {
        const li = document.createElement('li');
        li.className = 'guestbook-item';
        const top = document.createElement('div');
        top.className = 'guestbook-item__top';
        const n = document.createElement('span');
        n.className = 'guestbook-item__name';
        n.textContent = item.name;
        const st = document.createElement('span');
        st.className = 'guestbook-item__status';
        st.textContent = `${map[item.attending] || 'Có mặt'}${item.attending !== 'no' && item.guests > 1 ? ` · ${item.guests} người` : ''}`;
        top.append(n, st);
        li.appendChild(top);
        if (item.wish) {
          const w = document.createElement('p');
          w.className = 'guestbook-item__wish';
          w.textContent = item.wish;
          li.appendChild(w);
        }
        listEl.appendChild(li);
      }
    };

    renderList();

    const nameInput = form.querySelector(`#${uid}-name`);
    if (initialGuestName && !nameInput.value) nameInput.value = initialGuestName;
    const nameErr = form.querySelector(`#${uid}-err`);
    const guestsField = form.querySelector('.form-field--guests');
    const guestsSelect = form.querySelector(`#${uid}-guests`);
    const feedbackEl = form.querySelector('.js-rsvp-feedback');
    const submitBtn = form.querySelector('.js-rsvp-submit');

    const syncGuestsVisibility = () => {
      const attending = form.querySelector('input[name="attending"]:checked')?.value || 'yes';
      const hide = attending === 'no';
      if (guestsField) guestsField.hidden = hide;
      if (guestsSelect) guestsSelect.disabled = hide;
    };
    form.querySelectorAll('input[name="attending"]').forEach((radio) => {
      radio.addEventListener('change', syncGuestsVisibility);
    });
    syncGuestsVisibility();

    nameInput.addEventListener('input', () => {
      nameInput.removeAttribute('aria-invalid');
      nameErr.hidden = true;
    });

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      nameInput.removeAttribute('aria-invalid');
      nameErr.hidden = true;
      feedbackEl.hidden = true;

      const nameVal = nameInput.value.trim();
      if (!nameVal) {
        nameInput.setAttribute('aria-invalid', 'true');
        nameErr.querySelector('.error-text').textContent = 'Vui lòng nhập họ tên để mình ghi nhận nhé.';
        nameErr.hidden = false;
        nameInput.focus();
        return;
      }

      submitBtn.disabled = true;
      const span = submitBtn.querySelector('span');
      if (span) span.textContent = 'Đang gửi…';

      const result = await submitRsvp({
        name: nameVal,
        attending: form.querySelector('input[name="attending"]:checked')?.value || 'yes',
        guests: guestsSelect?.value || '1',
        wish: form.querySelector(`#${uid}-wish`)?.value || '',
      });

      submitBtn.disabled = false;
      if (span) span.textContent = 'Gửi xác nhận tham dự';
      form.reset();
      syncGuestsVisibility();
      renderList();

      feedbackEl.innerHTML = '';
      feedbackEl.classList.toggle('is-warning', !result.syncedRemote);
      const msgSpan = document.createElement('span');
      if (result.syncedRemote) {
        msgSpan.textContent = `✓ Đã gửi xác nhận & lời chúc từ ${result.entry.name}! Thẻ Stand Pass VIP đã mở khóa.`;
      } else if (!result.hasWebhook) {
        msgSpan.textContent = `✓ Đã lưu tạm trên máy bạn (chủ tiệc chưa bật đồng bộ trực tuyến). Thẻ Stand Pass VIP đã mở khóa.`;
      } else {
        msgSpan.textContent = `⚠ Không kết nối được máy chủ — đã lưu tạm trên máy bạn, vui lòng thử lại khi có mạng.`;
      }
      const viewVipBtn = document.createElement('button');
      viewVipBtn.type = 'button';
      viewVipBtn.className = 'btn btn--primary btn--sm';
      viewVipBtn.setAttribute('data-cursor-lock', '');
      viewVipBtn.textContent = 'Xem Thẻ VIP ngay →';
      viewVipBtn.addEventListener('click', () => {
        onViewVip?.();
      });
      feedbackEl.append(msgSpan, viewVipBtn);
      feedbackEl.hidden = false;
    });

    layout.append(form, gbBox);
    containerEl.appendChild(layout);

    if (webhookUrl && syncState === 'syncing') {
      pullRemote().then(() => {
        renderList();
      });
    }
  }

  if (webhookUrl) {
    pullRemote();
  }

  return { mountRsvpSection, pullRemote };
}
