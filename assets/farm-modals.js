/* Modals for My Farm: Crop Registration (Manual & Voice), Farms/Fields, Soil, Observations, Prefs. */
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

  function openCropModal(ctx, editCycle, initialTab) {
    var lang = ctx.lang;
    var tab = initialTab === 'voice' ? 'voice' : 'manual';
    var title = editCycle ? t(lang, 'editCrop') + ' ' + editCycle.crop_name : t(lang, 'addCrop');
    var tabsHtml = editCycle ? '' : (
      '<div class="farm-tabs">' +
        '<button type="button" class="farm-tab ' + (tab === 'manual' ? 'is-active' : '') + '" data-tab="manual">' + esc(t(lang, 'manualTab')) + '</button>' +
        '<button type="button" class="farm-tab ' + (tab === 'voice' ? 'is-active' : '') + '" data-tab="voice">' + esc(t(lang, 'voiceTab')) + '</button>' +
      '</div>'
    );

    var cropOptions = (ctx.catalog.crops || []).map(function (c) {
      return '<option value="' + esc(c.name) + '">';
    }).join('');
    var fieldOptions = ctx.fields.map(function (f) {
      return '<option value="' + f.id + '" ' + (editCycle && editCycle.field_id === f.id ? 'selected' : '') + '>' +
        esc(f.farm_name + ' · ' + f.name) + '</option>';
    }).join('');

    var todayStr = new Date().toISOString().slice(0, 10);
    var stages = (ctx.catalog.default_stages || []).map(function (s) {
      var sel = editCycle && editCycle.stage === s.key ? 'selected' : '';
      return '<option value="' + esc(s.key) + '" ' + sel + '>' + esc(s.label) + '</option>';
    }).join('');

    var manualHtml = '<form class="farm-form" id="cropManualForm" ' + (tab === 'voice' ? 'hidden' : '') + '>' +
      (editCycle ? '' : (
        '<label class="farm-field">Crop Name *' +
          '<input name="crop_name" list="rmCropList" required placeholder="Tomato, Ragi, Onion..." value="' + esc(editCycle ? editCycle.crop_name : '') + '">' +
          '<datalist id="rmCropList">' + cropOptions + '</datalist>' +
        '</label>'
      )) +
      '<div class="farm-form-row">' +
        '<label class="farm-field">Variety (optional)<input name="variety" placeholder="e.g. Arka Rakshak" value="' + esc(editCycle && editCycle.variety || '') + '"></label>' +
        '<label class="farm-field">Sowing / Transplant Date *<input type="date" name="sowing_date" max="' + todayStr + '" required value="' + esc(editCycle ? editCycle.sowing_date : todayStr) + '"></label>' +
      '</div>' +
      '<div class="farm-form-row">' +
        '<label class="farm-field">Cultivated Area<input type="number" step="0.01" min="0.01" name="area" placeholder="2" value="' + esc(editCycle && editCycle.area || '') + '"></label>' +
        '<label class="farm-field">Area Unit<select name="area_unit">' +
          '<option value="acres" ' + (editCycle && editCycle.area_unit === 'acres' ? 'selected' : '') + '>Acres</option>' +
          '<option value="hectares" ' + (editCycle && editCycle.area_unit === 'hectares' ? 'selected' : '') + '>Hectares</option>' +
          '<option value="guntas" ' + (editCycle && editCycle.area_unit === 'guntas' ? 'selected' : '') + '>Guntas</option>' +
        '</select></label>' +
      '</div>' +
      (editCycle ? '' : (
        '<label class="farm-field">Field *' +
          '<select name="field_id" id="cropFieldSelect">' +
            fieldOptions +
            '<option value="__new__">+ Create new field / farm</option>' +
          '</select>' +
        '</label>' +
        '<div id="newFieldInline" class="farm-form" ' + (ctx.fields.length ? 'hidden' : '') + '>' +
          '<div class="farm-form-row">' +
            '<label class="farm-field">Farm Location *<input name="location_name" placeholder="Kolar, Karnataka"></label>' +
            '<label class="farm-field">Field Identifier *<input name="field_name" placeholder="Field 1" value="Field 1"></label>' +
          '</div>' +
          '<div class="farm-form-row">' +
            '<label class="farm-field">Soil Type (if known)<input name="soil_type" placeholder="Red sandy loam"></label>' +
            '<label class="farm-field">GPS Coordinates<button type="button" class="btn-secondary btn-sm" id="cropGpsBtn">' + esc(t(lang, 'useGps')) + '</button><input type="hidden" name="latitude"><input type="hidden" name="longitude"><span id="cropGpsLabel" class="stat-meta"></span></label>' +
          '</div>' +
        '</div>'
      )) +
      '<div class="farm-form-row">' +
        (editCycle ? '' : '<label class="farm-field">Current Growth Stage<select name="stage">' + stages + '</select></label>') +
        '<label class="farm-field">Irrigation Method<select name="irrigation_method">' +
          '<option value="">Select...</option>' +
          '<option value="Drip">Drip</option><option value="Sprinkler">Sprinkler</option>' +
          '<option value="Furrow">Furrow</option><option value="Rainfed">Rainfed</option>' +
        '</select></label>' +
      '</div>' +
      '<button type="submit" class="btn-primary">' + esc(t(lang, 'saveCrop')) + '</button>' +
    '</form>';

    var voiceHtml = editCycle ? '' : (
      '<div class="voice-reg-box" id="cropVoiceBox" ' + (tab === 'manual' ? 'hidden' : '') + '>' +
        '<p class="stat-meta">' + esc(t(lang, 'voicePromptHint')) + '</p>' +
        '<div class="voice-reg-log" id="voiceRegLog"></div>' +
        '<div class="farm-form-row">' +
          '<button type="button" class="btn-primary" id="voiceRegMicBtn">' + esc(t(lang, 'speakBtn')) + '</button>' +
          '<form id="voiceRegTextForm" style="display:flex;gap:6px">' +
            '<input id="voiceRegInput" placeholder="Or type here..." style="flex:1;padding:8px 10px;border-radius:999px;border:1px solid var(--line-strong);background:var(--surface-2);color:var(--text)">' +
            '<button type="submit" class="btn-secondary btn-sm">' + esc(t(lang, 'sendText')) + '</button>' +
          '</form>' +
        '</div>' +
      '</div>'
    );

    openModal(title, tabsHtml + manualHtml + voiceHtml);
    bindCropModal(ctx, editCycle);
  }

  function bindCropModal(ctx, editCycle) {
    var body = document.getElementById('farmModalBody');
    var form = document.getElementById('cropManualForm');
    var voiceBox = document.getElementById('cropVoiceBox');
    body.querySelectorAll('.farm-tab').forEach(function (btn) {
      btn.addEventListener('click', function () {
        body.querySelectorAll('.farm-tab').forEach(function (b) { b.classList.remove('is-active'); });
        btn.classList.add('is-active');
        var isVoice = btn.getAttribute('data-tab') === 'voice';
        form.hidden = isVoice;
        if (voiceBox) voiceBox.hidden = !isVoice;
      });
    });

    var fieldSel = document.getElementById('cropFieldSelect');
    var inline = document.getElementById('newFieldInline');
    if (fieldSel && inline) {
      fieldSel.addEventListener('change', function () {
        inline.hidden = fieldSel.value !== '__new__';
      });
    }

    var gpsBtn = document.getElementById('cropGpsBtn');
    if (gpsBtn) {
      gpsBtn.addEventListener('click', function () {
        if (!navigator.geolocation) { toast('GPS not supported in this browser.'); return; }
        navigator.geolocation.getCurrentPosition(function (pos) {
          form.latitude.value = pos.coords.latitude.toFixed(5);
          form.longitude.value = pos.coords.longitude.toFixed(5);
          document.getElementById('cropGpsLabel').textContent = form.latitude.value + ', ' + form.longitude.value;
        }, function () { toast('Location permission denied — using town/village name.'); });
      });
    }

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var fd = new FormData(form);
      if (editCycle) {
        Api.updateCycle(editCycle.id, ctx.farmer.id, {
          variety: fd.get('variety') || null,
          area: fd.get('area') ? Number(fd.get('area')) : null,
          area_unit: fd.get('area_unit'),
          sowing_date: fd.get('sowing_date'),
          irrigation_method: fd.get('irrigation_method') || null
        }).then(function () {
          closeModal();
          ctx.reload(editCycle.id);
        }).catch(function (err) { toast(err.message); });
        return;
      }

      var fieldVal = fd.get('field_id');
      var ensureField = (fieldVal && fieldVal !== '__new__')
        ? Promise.resolve(Number(fieldVal))
        : (function () {
            var loc = (fd.get('location_name') || '').trim() || ctx.farmer.location_name || 'Kolar, Karnataka';
            var farmPromise = ctx.farms.length
              ? Promise.resolve(ctx.farms[0])
              : Api.createFarm({
                  farmer_id: ctx.farmer.id,
                  name: 'Main Farm',
                  location_name: loc,
                  latitude: fd.get('latitude') ? Number(fd.get('latitude')) : null,
                  longitude: fd.get('longitude') ? Number(fd.get('longitude')) : null
                });
            return farmPromise.then(function (farm) {
              return Api.createField({
                farm_id: farm.id,
                name: (fd.get('field_name') || 'Field 1').trim(),
                area: fd.get('area') ? Number(fd.get('area')) : null,
                area_unit: fd.get('area_unit') || 'acres',
                soil_type: fd.get('soil_type') || null,
                irrigation_method: fd.get('irrigation_method') || null
              }).then(function (f) { return f.id; });
            });
          })();

      ensureField.then(function (fieldId) {
        return Api.createCycle({
          field_id: fieldId,
          crop_name: fd.get('crop_name'),
          variety: fd.get('variety') || null,
          area: fd.get('area') ? Number(fd.get('area')) : null,
          area_unit: fd.get('area_unit'),
          sowing_date: fd.get('sowing_date'),
          stage: fd.get('stage') || 'sowing',
          irrigation_method: fd.get('irrigation_method') || null
        });
      }).then(function (cycle) {
        closeModal();
        Api.generateNotifications(ctx.farmer.id).finally(function () { ctx.reload(cycle.id); });
      }).catch(function (err) { toast(err.message); });
    });

    if (voiceBox) bindVoiceRegistration(ctx);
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
      if (res.saved || (res.data && res.data.saved)) {
        ctx.reload((res.data && res.data.crop_id) || res.cycle_id || null);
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

  function openFieldsModal(ctx) {
    var farmsHtml = ctx.farms.map(function (fa) {
      return '<li><b>' + esc(fa.name) + '</b> · ' + esc(fa.location_name || 'No location') + '</li>';
    }).join('') || '<li>No farms yet.</li>';
    var fieldsHtml = ctx.fields.map(function (f) {
      return '<li><b>' + esc(f.name) + '</b> (' + esc(f.farm_name) + ') · ' + esc(f.area || '?') + ' ' + esc(f.area_unit) + '</li>';
    }).join('') || '<li>No fields yet.</li>';

    var farmOptions = ctx.farms.map(function (fa) {
      return '<option value="' + fa.id + '">' + esc(fa.name) + '</option>';
    }).join('');

    var html = '<div class="farm-form">' +
      '<div class="detail-panel"><h4>Farms</h4><ul class="farm-list-compact">' + farmsHtml + '</ul></div>' +
      '<form class="farm-form" id="newFarmForm"><div class="farm-form-row">' +
        '<input name="name" required placeholder="New Farm Name">' +
        '<input name="location_name" placeholder="Village / Town">' +
      '</div><button type="submit" class="btn-secondary btn-sm">+ Add Farm</button></form>' +
      '<div class="detail-panel"><h4>Fields</h4><ul class="farm-list-compact">' + fieldsHtml + '</ul></div>' +
      (ctx.farms.length ? (
        '<form class="farm-form" id="newFieldForm"><div class="farm-form-row">' +
          '<select name="farm_id">' + farmOptions + '</select>' +
          '<input name="name" required placeholder="Field Name (e.g. North Plot)">' +
        '</div><div class="farm-form-row">' +
          '<input type="number" step="0.01" min="0.01" name="area" placeholder="Area">' +
          '<select name="area_unit"><option value="acres">Acres</option><option value="hectares">Hectares</option><option value="guntas">Guntas</option></select>' +
        '</div><button type="submit" class="btn-primary btn-sm">+ Add Field</button></form>'
      ) : '') +
    '</div>';

    openModal(t(ctx.lang, 'manageFields'), html);
    document.getElementById('newFarmForm').addEventListener('submit', function (e) {
      e.preventDefault();
      var fd = new FormData(e.target);
      Api.createFarm({
        farmer_id: ctx.farmer.id,
        name: fd.get('name'),
        location_name: fd.get('location_name') || null
      }).then(function () { ctx.reload().then(function () { openFieldsModal(ctx); }); })
        .catch(function (err) { toast(err.message); });
    });
    var nf = document.getElementById('newFieldForm');
    if (nf) {
      nf.addEventListener('submit', function (e) {
        e.preventDefault();
        var fd = new FormData(nf);
        Api.createField({
          farm_id: Number(fd.get('farm_id')),
          name: fd.get('name'),
          area: fd.get('area') ? Number(fd.get('area')) : null,
          area_unit: fd.get('area_unit')
        }).then(function () { ctx.reload().then(function () { openFieldsModal(ctx); }); })
          .catch(function (err) { toast(err.message); });
      });
    }
  }

  function openSoilModal(ctx, cycle) {
    var html = '<form class="farm-form" id="soilForm">' +
      '<div class="farm-form-row">' +
        '<label class="farm-field">Soil Type<input name="soil_type" placeholder="Red loam"></label>' +
        '<label class="farm-field">Verification *<select name="verification_status">' +
          '<option value="verified_lab">Verified Lab / Soil Health Card</option>' +
          '<option value="farmer_reported">Farmer Reported</option>' +
          '<option value="estimated_geospatial">Estimated Geospatial</option>' +
        '</select></label>' +
      '</div>' +
      '<div class="farm-form-row">' +
        '<label class="farm-field">pH (0-14)<input type="number" step="0.1" min="0" max="14" name="ph"></label>' +
        '<label class="farm-field">Organic Carbon (%)<input type="number" step="0.01" min="0" name="organic_carbon"></label>' +
      '</div>' +
      '<div class="farm-form-row">' +
        '<label class="farm-field">N / P / K (kg/ha)<div style="display:flex;gap:4px">' +
          '<input type="number" step="1" name="nitrogen" placeholder="N">' +
          '<input type="number" step="1" name="phosphorus" placeholder="P">' +
          '<input type="number" step="1" name="potassium" placeholder="K">' +
        '</div></label>' +
        '<label class="farm-field">Data Source *<input name="source" required value="Soil Health Card"></label>' +
      '</div>' +
      '<button type="submit" class="btn-primary">Save Soil Record</button></form>';
    openModal('Add Soil Record', html);
    document.getElementById('soilForm').addEventListener('submit', function (e) {
      e.preventDefault();
      var fd = new FormData(e.target);
      var num = function (k) { return fd.get(k) ? Number(fd.get(k)) : null; };
      Api.addSoil({
        field_id: cycle.field_id,
        soil_type: fd.get('soil_type') || null,
        ph: num('ph'),
        organic_carbon: num('organic_carbon'),
        nitrogen: num('nitrogen'),
        phosphorus: num('phosphorus'),
        potassium: num('potassium'),
        source: fd.get('source'),
        verification_status: fd.get('verification_status')
      }).then(function () { closeModal(); ctx.reload(cycle.id); })
        .catch(function (err) { toast(err.message); });
    });
  }

  function openObsModal(ctx, cycle) {
    var html = '<form class="farm-form" id="obsForm">' +
      '<label class="farm-field">Observation Type<select name="kind">' +
        '<option value="yellow_leaves">Leaf discoloration / Yellow leaves</option>' +
        '<option value="pest">Pest symptoms</option>' +
        '<option value="disease">Disease symptoms</option>' +
        '<option value="soil_moisture">Soil moisture</option>' +
        '<option value="irrigation">Irrigation</option>' +
        '<option value="growth">Plant growth</option>' +
        '<option value="damage">Crop damage</option>' +
      '</select></label>' +
      '<label class="farm-field">Notes<textarea name="note" rows="3" placeholder="Describe what you see in the field..."></textarea></label>' +
      '<label class="farm-field">' + esc(t(ctx.lang, 'uploadPhoto')) + ' (optional)<input type="file" name="image" accept="image/jpeg,image/png,image/webp"></label>' +
      '<button type="submit" class="btn-primary">Save Observation</button></form>';
    openModal('Log Field Observation', html);
    document.getElementById('obsForm').addEventListener('submit', function (e) {
      e.preventDefault();
      var fd = new FormData(e.target);
      var file = fd.get('image');
      var req = (file && file.size > 0)
        ? (function () {
            fd.append('farmer_id', String(ctx.farmer.id));
            fd.append('cycle_id', String(cycle.id));
            fd.append('lang', ctx.lang);
            return Api.addPhotoObservation(fd);
          })()
        : Api.addObservation({
            farmer_id: ctx.farmer.id,
            field_id: cycle.field_id,
            cycle_id: cycle.id,
            kind: fd.get('kind'),
            note: fd.get('note') || null,
            language: ctx.lang
          });
      req.then(function () {
        closeModal();
        Api.generateNotifications(ctx.farmer.id).finally(function () { ctx.reload(cycle.id); });
      }).catch(function (err) { toast(err.message); });
    });
  }

  function openPrefsModal(ctx) {
    Api.getPrefs(ctx.farmer.id).then(function (prefs) {
      var html = '<form class="farm-form" id="prefsForm">' +
        '<div class="farm-form-row">' +
          '<label class="farm-field">' + esc(t(ctx.lang, 'quietStart')) + '<input type="time" name="quiet_start" value="' + esc(prefs.quiet_start) + '"></label>' +
          '<label class="farm-field">' + esc(t(ctx.lang, 'quietEnd')) + '<input type="time" name="quiet_end" value="' + esc(prefs.quiet_end) + '"></label>' +
        '</div>' +
        '<button type="submit" class="btn-primary">' + esc(t(ctx.lang, 'savePrefs')) + '</button></form>';
      openModal(t(ctx.lang, 'prefsTitle'), html);
      document.getElementById('prefsForm').addEventListener('submit', function (e) {
        e.preventDefault();
        var fd = new FormData(e.target);
        Api.savePrefs({
          farmer_id: ctx.farmer.id,
          quiet_start: fd.get('quiet_start'),
          quiet_end: fd.get('quiet_end'),
          enabled_categories: prefs.enabled_categories || []
        }).then(function () { closeModal(); toast('Preferences saved.'); })
          .catch(function (err) { toast(err.message); });
      });
    });
  }

  window.RMFarmModals = {
    close: closeModal,
    openCrop: openCropModal,
    openFields: openFieldsModal,
    openSoil: openSoilModal,
    openObs: openObsModal,
    openPrefs: openPrefsModal
  };
})();
