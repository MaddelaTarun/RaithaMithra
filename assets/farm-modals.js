/* Simple modals for My Farm: Add Crop (Manual & Voice), Location Search, Report Issue. */
(function () {
  'use strict';

  var Api = window.RMFarmApi;
  var I18n = window.RMFarmI18n;

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  function t(lang, key, vars) { return I18n.t(lang, key, vars); }

  function openModal(title, html) {
    document.getElementById('farmModalTitle').textContent = title;
    document.getElementById('farmModalBody').innerHTML = html;
    document.getElementById('farmModalBackdrop').hidden = false;
  }

  function closeModal() {
    document.getElementById('farmModalBackdrop').hidden = true;
    document.getElementById('farmModalBody').innerHTML = '';
  }

  function toast(msg) {
    if (window.RMApp && window.RMApp.toast) window.RMApp.toast(msg);
  }

  function openCropModal(ctx, initialTab) {
    var lang = ctx.lang;
    var tab = initialTab === 'voice' ? 'voice' : 'manual';
    var cropOptions = (ctx.catalog.crops || []).map(function (c) {
      return '<option value="' + esc(c.name) + '">';
    }).join('');
    var todayStr = new Date().toISOString().slice(0, 10);

    var tabsHtml = '<div class="farm-tabs">' +
      '<button type="button" class="farm-tab ' + (tab === 'manual' ? 'is-active' : '') + '" data-tab="manual">' + esc(t(lang, 'manualTab')) + '</button>' +
      '<button type="button" class="farm-tab ' + (tab === 'voice' ? 'is-active' : '') + '" data-tab="voice">' + esc(t(lang, 'voiceTab')) + '</button>' +
    '</div>';

    var manualHtml = '<form class="farm-form" id="cropManualForm" ' + (tab === 'voice' ? 'hidden' : '') + '>' +
      '<label class="farm-field">Crop Name *' +
        '<input name="crop_name" list="rmCropList" required placeholder="Tomato, Ragi, Onion...">' +
        '<datalist id="rmCropList">' + cropOptions + '</datalist>' +
      '</label>' +
      '<label class="farm-field">Farm Location *' +
        '<div style="display:flex;gap:6px">' +
          '<input name="location_name" id="cropLocInput" required placeholder="Mysore, Kolar..." value="' + esc(ctx.farmer.location_name || '') + '">' +
          '<button type="button" class="btn-secondary btn-sm" id="cropGpsBtn">' + esc(t(lang, 'useGps')) + '</button>' +
        '</div>' +
        '<input type="hidden" name="latitude"><input type="hidden" name="longitude">' +
        '<span id="cropGpsLabel" class="stat-meta"></span>' +
      '</label>' +
      '<div class="farm-form-row">' +
        '<label class="farm-field">Cultivated Area (acres) *<input type="number" step="0.01" min="0.01" name="area" required placeholder="1"></label>' +
        '<label class="farm-field">Sowing Date *<input type="date" name="sowing_date" max="' + todayStr + '" required value="' + todayStr + '"></label>' +
      '</div>' +
      '<button type="submit" class="btn-primary">' + esc(t(lang, 'saveCrop')) + '</button>' +
    '</form>';

    var voiceHtml = '<div class="voice-reg-box" id="cropVoiceBox" ' + (tab === 'manual' ? 'hidden' : '') + '>' +
      '<p class="stat-meta">' + esc(t(lang, 'voicePromptHint')) + '</p>' +
      '<div class="voice-reg-log" id="voiceRegLog"></div>' +
      '<div class="farm-form-row">' +
        '<button type="button" class="btn-primary" id="voiceRegMicBtn">' + esc(t(lang, 'speakBtn')) + '</button>' +
        '<form id="voiceRegTextForm" style="display:flex;gap:6px">' +
          '<input id="voiceRegInput" placeholder="Or type here..." style="flex:1;padding:8px 10px;border-radius:999px;border:1px solid var(--line-strong);background:var(--surface-2);color:var(--text)">' +
          '<button type="submit" class="btn-secondary btn-sm">' + esc(t(lang, 'sendText')) + '</button>' +
        '</form>' +
      '</div>' +
    '</div>';

    openModal(t(lang, 'addCrop'), tabsHtml + manualHtml + voiceHtml);
    bindCropModal(ctx);
  }

  function bindCropModal(ctx) {
    var body = document.getElementById('farmModalBody');
    var form = document.getElementById('cropManualForm');
    var voiceBox = document.getElementById('cropVoiceBox');
    body.querySelectorAll('.farm-tab').forEach(function (btn) {
      btn.addEventListener('click', function () {
        body.querySelectorAll('.farm-tab').forEach(function (b) { b.classList.remove('is-active'); });
        btn.classList.add('is-active');
        var isVoice = btn.getAttribute('data-tab') === 'voice';
        form.hidden = isVoice;
        voiceBox.hidden = !isVoice;
      });
    });

    document.getElementById('cropGpsBtn').addEventListener('click', function () {
      if (!navigator.geolocation) { toast('GPS not supported.'); return; }
      navigator.geolocation.getCurrentPosition(function (pos) {
        form.latitude.value = pos.coords.latitude.toFixed(5);
        form.longitude.value = pos.coords.longitude.toFixed(5);
        document.getElementById('cropGpsLabel').textContent = 'GPS: ' + form.latitude.value + ', ' + form.longitude.value;
      }, function () { toast('Location permission denied — enter town/village name.'); });
    });

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var fd = new FormData(form);
      var loc = (fd.get('location_name') || '').trim();
      var lat = fd.get('latitude') ? Number(fd.get('latitude')) : null;
      var lon = fd.get('longitude') ? Number(fd.get('longitude')) : null;
      var area = Number(fd.get('area'));

      var farmPromise = Api.createFarm({
        farmer_id: ctx.farmer.id,
        name: loc + ' Farm',
        location_name: loc,
        latitude: lat,
        longitude: lon
      });

      farmPromise.then(function (farm) {
        return Api.createField({
          farm_id: farm.id,
          name: fd.get('crop_name') + ' Plot',
          area: area,
          area_unit: 'acres'
        });
      }).then(function (field) {
        return Api.createCycle({
          field_id: field.id,
          crop_name: fd.get('crop_name'),
          area: area,
          area_unit: 'acres',
          sowing_date: fd.get('sowing_date'),
          stage: 'sowing'
        });
      }).then(function (cycle) {
        closeModal();
        Api.generateNotifications(ctx.farmer.id).finally(function () { ctx.reload(cycle.id); });
      }).catch(function (err) { toast(err.message); });
    });

    bindVoiceRegistration(ctx);
  }

  function bindVoiceRegistration(ctx) {
    var log = document.getElementById('voiceRegLog');
    var micBtn = document.getElementById('voiceRegMicBtn');
    var textForm = document.getElementById('voiceRegTextForm');
    var input = document.getElementById('voiceRegInput');
    var recorder = null;
    var chunks = [];

    function appendBubble(who, text) {
      log.insertAdjacentHTML('beforeend', '<div class="voice-bubble is-' + who + '">' + esc(text) + '</div>');
      log.scrollTop = log.scrollHeight;
    }

    function handleAnswer(res) {
      appendBubble('bot', res.text || '');
      if (window.RMApp && window.RMApp.speak) window.RMApp.speak(res.text || '', ctx.lang, null);
      if (res.data && res.data.saved) {
        Api.generateNotifications(ctx.farmer.id).finally(function () {
          ctx.reload(res.data.crop_id || null);
        });
      }
    }

    textForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var txt = input.value.trim();
      if (!txt) return;
      input.value = '';
      appendBubble('user', txt);
      Api.chat(ctx.farmer.id, ctx.lang, txt).then(handleAnswer).catch(function (err) { toast(err.message); });
    });

    micBtn.addEventListener('click', function () {
      if (recorder && recorder.state === 'recording') {
        recorder.stop();
        micBtn.textContent = t(ctx.lang, 'speakBtn');
        return;
      }
      if (!navigator.mediaDevices || !window.MediaRecorder) {
        toast('Microphone unavailable — please type below.');
        return;
      }
      navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
        chunks = [];
        recorder = new MediaRecorder(stream);
        recorder.ondataavailable = function (ev) { if (ev.data.size) chunks.push(ev.data); };
        recorder.onstop = function () {
          stream.getTracks().forEach(function (tr) { tr.stop(); });
          var blob = new Blob(chunks, { type: recorder.mimeType || 'audio/webm' });
          var fd = new FormData();
          fd.append('audio', blob, 'voice.webm');
          fd.append('farmer_id', String(ctx.farmer.id));
          fd.append('lang', ctx.lang);
          Api.voice(fd).then(function (res) {
            if (res.transcript) appendBubble('user', res.transcript);
            handleAnswer(res);
          }).catch(function (err) { toast(err.message); });
        };
        recorder.start();
        micBtn.textContent = t(ctx.lang, 'stopBtn');
      }).catch(function () { toast('Microphone permission denied.'); });
    });
  }

  function openLocationModal(ctx, farmId) {
    var html = '<form class="farm-form" id="locSearchForm">' +
      '<label class="farm-field">Search Town / Village *' +
        '<div style="display:flex;gap:6px">' +
          '<input name="q" required placeholder="e.g. Mysore, Kolar, Mandya">' +
          '<button type="submit" class="btn-primary btn-sm">Search</button>' +
        '</div>' +
      '</label>' +
      '<div class="loc-search-results" id="locSearchResults"></div>' +
    '</form>';
    openModal(t(ctx.lang, 'changeLocation'), html);
    document.getElementById('locSearchForm').addEventListener('submit', function (e) {
      e.preventDefault();
      var q = new FormData(e.target).get('q').trim();
      var box = document.getElementById('locSearchResults');
      box.innerHTML = '<p class="stat-meta">Searching...</p>';
      Api.searchLocations(q).then(function (res) {
        var list = res.locations || [];
        if (!list.length) {
          box.innerHTML = '<p class="stat-meta">' + esc(res.error || 'No locations found. Try just the town name.') + '</p>';
          return;
        }
        box.innerHTML = list.map(function (loc, idx) {
          return '<button type="button" class="loc-result-btn" data-idx="' + idx + '">' + esc(loc.label) + '</button>';
        }).join('');
        box.querySelectorAll('.loc-result-btn').forEach(function (btn) {
          btn.addEventListener('click', function () {
            var chosen = list[Number(btn.getAttribute('data-idx'))];
            Api.updateFarm(farmId, {
              location_name: chosen.label,
              latitude: chosen.latitude,
              longitude: chosen.longitude
            }).then(function () {
              closeModal();
              ctx.reload(ctx.selectedCycleId);
            }).catch(function (err) { toast(err.message); });
          });
        });
      });
    });
  }

  function openObsModal(ctx, cycle) {
    var html = '<form class="farm-form" id="obsForm">' +
      '<label class="farm-field">What did you notice?<select name="kind">' +
        '<option value="yellow_leaves">Yellow leaves</option>' +
        '<option value="pest">Pest / insects</option>' +
        '<option value="disease">Disease / spots</option>' +
        '<option value="soil_moisture">Soil dry / wet</option>' +
        '<option value="damage">Crop damage</option>' +
      '</select></label>' +
      '<label class="farm-field">Details (optional)<textarea name="note" rows="3" placeholder="Describe what you see..."></textarea></label>' +
      '<button type="submit" class="btn-primary">Save &amp; Update Advice</button></form>';
    openModal(t(ctx.lang, 'reportIssue'), html);
    document.getElementById('obsForm').addEventListener('submit', function (e) {
      e.preventDefault();
      var fd = new FormData(e.target);
      Api.addObservation({
        farmer_id: ctx.farmer.id,
        field_id: cycle.field_id,
        cycle_id: cycle.id,
        kind: fd.get('kind'),
        note: fd.get('note') || null,
        language: ctx.lang
      }).then(function () {
        closeModal();
        Api.generateNotifications(ctx.farmer.id).finally(function () { ctx.reload(cycle.id); });
      }).catch(function (err) { toast(err.message); });
    });
  }

  window.RMFarmModals = {
    close: closeModal,
    openCrop: openCropModal,
    openLocation: openLocationModal,
    openObs: openObsModal
  };
})();
