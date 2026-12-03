/* 4-step One-Question-at-a-Time Crop Registration Wizard (Voice + Text + Use My Location). */
(function () {
  'use strict';

  var Api = window.RMFarmApi;
  var I18n = window.RMFarmI18n;
  var DRAFT_KEY = 'rm-reg-draft';

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  function t(lang, key, vars) { return I18n.t(lang, key, vars); }

  function loadDraft() {
    try {
      var raw = localStorage.getItem(DRAFT_KEY);
      return raw ? JSON.parse(raw) : { step: 1 };
    } catch (e) { return { step: 1 }; }
  }

  function saveDraft(draft) {
    try { localStorage.setItem(DRAFT_KEY, JSON.stringify(draft)); } catch (e) {}
  }

  function clearDraft() {
    try { localStorage.removeItem(DRAFT_KEY); } catch (e) {}
  }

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

  function normalizeDateInput(raw) {
    var s = (raw || '').trim().toLowerCase();
    var today = new Date();
    if (!s) return null;
    if (/^(today|आज|ಇಂದು|இன்று)$/.test(s)) return today.toISOString().slice(0, 10);
    if (/^(yesterday|कल|ನಿನ್ನೆ|நேற்று)$/.test(s)) {
      today.setDate(today.getDate() - 1);
      return today.toISOString().slice(0, 10);
    }
    var daysMatch = s.match(/(\d+)\s*(?:days?|दिन|ದಿನ|நாட்)/);
    if (daysMatch) {
      today.setDate(today.getDate() - Number(daysMatch[1]));
      return today.toISOString().slice(0, 10);
    }
    if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return s;
    return null;
  }

  function parseAreaInput(raw) {
    var s = (raw || '').trim().toLowerCase();
    var numMatch = s.match(/(\d+(?:\.\d+)?)/);
    var num = numMatch ? Number(numMatch[1]) : NaN;
    if (!num || num <= 0) return null;
    var unit = 'acres';
    if (/hectare|ha|हेक्टेयर|ಹೆಕ್ಟೇರ್|ஹெக்டேர்/.test(s)) unit = 'hectares';
    else if (/gunta|गुंटा|ಗುಂಟೆ|குண்டா/.test(s)) unit = 'guntas';
    return { area: num, unit: unit };
  }

  function renderWizard(ctx) {
    var lang = ctx.lang;
    var d = loadDraft();
    var step = d.step || 1;
    var todayStr = new Date().toISOString().slice(0, 10);
    var html = '<div class="farm-form">';

    if (step === 1) {
      var opts = (ctx.catalog.crops || []).map(function (c) {
        return '<option value="' + esc(c.name) + '">' + esc(I18n.cropLabel(lang, c.id)) + '</option>';
      }).join('');
      html += '<p><strong>' + esc(t(lang, 'q1Crop')) + '</strong></p>' +
        '<input id="wizInput" list="wizCropList" placeholder="Tomato, Ragi..." value="' + esc(d.crop_name || '') + '">' +
        '<datalist id="wizCropList">' + opts + '</datalist>';
    } else if (step === 2) {
      html += '<p><strong>' + esc(t(lang, 'q2Area')) + '</strong></p>' +
        '<div class="farm-form-row">' +
          '<input id="wizAreaVal" type="number" step="0.01" min="0.01" placeholder="1" value="' + esc(d.area || '') + '">' +
          '<select id="wizAreaUnit">' +
            '<option value="acres" ' + (d.area_unit === 'acres' ? 'selected' : '') + '>' + esc(I18n.unitLabel(lang, 'acres')) + '</option>' +
            '<option value="guntas" ' + (d.area_unit === 'guntas' ? 'selected' : '') + '>' + esc(I18n.unitLabel(lang, 'guntas')) + '</option>' +
            '<option value="hectares" ' + (d.area_unit === 'hectares' ? 'selected' : '') + '>' + esc(I18n.unitLabel(lang, 'hectares')) + '</option>' +
          '</select>' +
        '</div>';
    } else if (step === 3) {
      html += '<p><strong>' + esc(t(lang, 'q3Date')) + '</strong></p>' +
        '<input id="wizDate" type="date" max="' + todayStr + '" value="' + esc(d.sowing_date || todayStr) + '">';
    } else if (step === 4) {
      html += '<p><strong>' + esc(t(lang, 'q4Location')) + '</strong></p>' +
        '<div style="display:flex;gap:8px;flex-wrap:wrap">' +
          '<button type="button" class="btn-secondary btn-sm" id="wizGpsBtn">' + esc(t(lang, 'useMyLocation')) + '</button>' +
          '<input id="wizLoc" style="flex:1" autocomplete="off" placeholder="Mysore, Kolar..." value="' + esc(d.location_name || '') + '">' +
        '</div>' +
        '<div id="wizLocResults" class="loc-search-results"></div>' +
        '<span id="wizGpsStatus" class="stat-meta">' + (d.latitude ? esc((d.location_name || '') + ' (' + d.latitude + ', ' + d.longitude + ')') : '') + '</span>';
    } else {
      html += '<p><strong>' + esc(t(lang, 'confirmSummary')) + '</strong></p>' +
        '<ul class="farm-list-compact">' +
          '<li>' + esc(I18n.cropLabel(lang, d.crop_name)) + '</li>' +
          '<li>' + esc(d.area + ' ' + I18n.unitLabel(lang, d.area_unit)) + '</li>' +
          '<li>' + esc(t(lang, 'sownOn', { date: d.sowing_date })) + '</li>' +
          '<li>' + esc(d.location_name) + (d.latitude ? ' (' + d.latitude + ', ' + d.longitude + ')' : '') + '</li>' +
        '</ul>';
    }

    html += '<div id="wizVoiceErr" class="stat-meta" style="color:var(--red-text)"></div>' +
      '<div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-top:6px">' +
        (step <= 4 ? '<button type="button" class="btn-secondary" id="wizMicBtn">🎤 ' + esc(t(lang, 'speakBtn')) + '</button>' : '<span></span>') +
        '<div style="display:flex;gap:8px">' +
          (step > 1 ? '<button type="button" class="btn-secondary" id="wizBackBtn">' + esc(t(lang, 'backBtn')) + '</button>' : '') +
          (step <= 4
            ? '<button type="button" class="btn-primary" id="wizNextBtn">' + esc(t(lang, 'nextBtn')) + '</button>'
            : '<button type="button" class="btn-primary" id="wizSaveBtn">' + esc(t(lang, 'saveCrop')) + '</button>') +
        '</div>' +
      '</div></div>';

    openModal(t(lang, 'addCrop'), html);
    bindWizardEvents(ctx, step);
  }

  function bindWizardEvents(ctx, step) {
    var lang = ctx.lang;
    var backBtn = document.getElementById('wizBackBtn');
    var nextBtn = document.getElementById('wizNextBtn');
    var saveBtn = document.getElementById('wizSaveBtn');
    var micBtn = document.getElementById('wizMicBtn');
    var gpsBtn = document.getElementById('wizGpsBtn');

    if (backBtn) {
      backBtn.addEventListener('click', function () {
        var d = loadDraft();
        d.step = Math.max(1, step - 1);
        saveDraft(d);
        renderWizard(ctx);
      });
    }

    if (gpsBtn) {
      var wizLocEl = document.getElementById('wizLoc');
      var wizResEl = document.getElementById('wizLocResults');
      var locTimer = null;
      var status = document.getElementById('wizGpsStatus');

      var setLocationData = function (name, lat, lon) {
        var d = loadDraft();
        d.location_name = name;
        d.latitude = lat;
        d.longitude = lon;
        saveDraft(d);
        if (wizLocEl) wizLocEl.value = name;
        if (wizResEl) wizResEl.innerHTML = '';
        if (status) status.textContent = name + (lat != null ? ' (' + lat + ', ' + lon + ')' : '');
      };

      if (wizLocEl && wizResEl) {
        wizLocEl.addEventListener('input', function () {
          clearTimeout(locTimer);
          var q = wizLocEl.value.trim();
          var d = loadDraft();
          if (d.location_name !== q) { d.latitude = null; d.longitude = null; saveDraft(d); }
          if (q.length < 2) { wizResEl.innerHTML = ''; return; }
          locTimer = setTimeout(function () {
            Api.searchLocations(q).then(function (res) {
              var list = res.locations || [];
              wizResEl.innerHTML = list.map(function (loc, idx) {
                return '<button type="button" class="loc-result-btn" data-wloc-idx="' + idx + '">' + esc(loc.label) + '</button>';
              }).join('');
              wizResEl.querySelectorAll('[data-wloc-idx]').forEach(function (btn) {
                btn.addEventListener('click', function () {
                  var chosen = list[Number(btn.getAttribute('data-wloc-idx'))];
                  setLocationData(chosen.label, chosen.latitude, chosen.longitude);
                });
              });
            }).catch(function () {});
          }, 250);
        });
      }

      gpsBtn.addEventListener('click', function () {
        if (!navigator.geolocation) {
          status.textContent = 'GPS unavailable in this browser — type your town/village.';
          return;
        }
        gpsBtn.disabled = true;
        status.textContent = 'Detecting location...';
        navigator.geolocation.getCurrentPosition(function (pos) {
          gpsBtn.disabled = false;
          var lat = Number(pos.coords.latitude.toFixed(5));
          var lon = Number(pos.coords.longitude.toFixed(5));
          Api.reverseGeocode(lat, lon).then(function (geo) {
            setLocationData(geo.label || (lat + ', ' + lon), lat, lon);
          }).catch(function () {
            setLocationData(lat + ', ' + lon, lat, lon);
          });
        }, function (err) {
          gpsBtn.disabled = false;
          var reason = err && err.code === 1
            ? 'Location permission denied — type your town/village below.'
            : (err && err.code === 3 ? 'Location timed out — type your town/village below.' : 'Location unavailable — type your town/village below.');
          status.textContent = reason;
        }, { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 });
      });
    }

    if (nextBtn) {
      nextBtn.addEventListener('click', function () {
        var d = loadDraft();
        if (step === 1) {
          var crop = (document.getElementById('wizInput').value || '').trim();
          if (!crop) { toast(t(lang, 'q1Crop')); return; }
          d.crop_name = crop;
          d.step = 2;
        } else if (step === 2) {
          var area = Number(document.getElementById('wizAreaVal').value);
          if (!area || area <= 0) { toast(t(lang, 'q2Area')); return; }
          d.area = area;
          d.area_unit = document.getElementById('wizAreaUnit').value || 'acres';
          d.step = 3;
        } else if (step === 3) {
          var dt = document.getElementById('wizDate').value;
          if (!dt) { toast(t(lang, 'q3Date')); return; }
          d.sowing_date = dt;
          d.step = 4;
        } else if (step === 4) {
          var loc = (document.getElementById('wizLoc').value || '').trim();
          if (!loc) { toast(t(lang, 'q4Location')); return; }
          if (d.latitude != null && d.longitude != null && d.location_name === loc) {
            d.step = 5;
            saveDraft(d);
            renderWizard(ctx);
            return;
          }
          nextBtn.disabled = true;
          Api.searchLocations(loc).then(function (res) {
            var first = (res.locations || [])[0];
            d.location_name = first ? first.label : loc;
            d.latitude = first ? first.latitude : null;
            d.longitude = first ? first.longitude : null;
          }).catch(function () {
            d.location_name = loc;
          }).finally(function () {
            nextBtn.disabled = false;
            d.step = 5;
            saveDraft(d);
            renderWizard(ctx);
          });
          return;
        }
        saveDraft(d);
        renderWizard(ctx);
      });
    }

    if (saveBtn) {
      saveBtn.addEventListener('click', function () {
        var d = loadDraft();
        Api.createFarm({
          farmer_id: ctx.farmer.id,
          name: d.location_name + ' Farm',
          location_name: d.location_name,
          latitude: d.latitude || null,
          longitude: d.longitude || null
        }).then(function (farm) {
          return Api.createField({
            farm_id: farm.id,
            name: d.crop_name + ' Plot',
            area: d.area,
            area_unit: d.area_unit || 'acres'
          });
        }).then(function (field) {
          return Api.createCycle({
            field_id: field.id,
            crop_name: d.crop_name,
            area: d.area,
            area_unit: d.area_unit || 'acres',
            sowing_date: d.sowing_date,
            stage: 'sowing'
          });
        }).then(function (cycle) {
          clearDraft();
          closeModal();
          Api.generateNotifications(ctx.farmer.id, ctx.lang).finally(function () { ctx.reload(cycle.id); });
        }).catch(function (err) { toast(err.message); });
      });
    }

    if (micBtn) {
      var recorder = null;
      var chunks = [];
      micBtn.addEventListener('click', function () {
        if (recorder && recorder.state === 'recording') {
          recorder.stop();
          micBtn.textContent = '🎤 ' + t(lang, 'speakBtn');
          return;
        }
        if (!navigator.mediaDevices || !window.MediaRecorder) {
          document.getElementById('wizVoiceErr').textContent = t(lang, 'voiceFailed');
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
            fd.append('lang', lang);
            Api.voice(fd).then(function (res) {
              var tr = (res.transcript || '').trim();
              if (!tr) { document.getElementById('wizVoiceErr').textContent = t(lang, 'voiceFailed'); return; }
              var d = loadDraft();
              var extracted = (res.data && res.data.draft) || {};
              if (extracted.crop_name) d.crop_name = extracted.crop_name;
              if (extracted.area) { d.area = extracted.area; d.area_unit = extracted.area_unit || 'acres'; }
              if (extracted.sowing_date) d.sowing_date = extracted.sowing_date;
              if (extracted.location) d.location_name = extracted.location;

              if (step === 1 && !d.crop_name) d.crop_name = tr;
              if (step === 2 && !d.area) {
                var parsedArea = parseAreaInput(tr);
                if (parsedArea) { d.area = parsedArea.area; d.area_unit = parsedArea.unit; }
              }
              if (step === 3 && !d.sowing_date) {
                var parsedDate = normalizeDateInput(tr);
                if (parsedDate) d.sowing_date = parsedDate;
              }
              if (step === 4 && !d.location_name) d.location_name = tr;

              if (!d.crop_name) d.step = 1;
              else if (!d.area) d.step = 2;
              else if (!d.sowing_date) d.step = 3;
              else if (!d.location_name) d.step = 4;
              else d.step = 5;
              saveDraft(d);
              renderWizard(ctx);
            }).catch(function (err) {
              document.getElementById('wizVoiceErr').textContent = err.message || t(lang, 'voiceFailed');
            });
          };
          recorder.start();
          micBtn.textContent = '⏹ ' + t(lang, 'stopBtn');
        }).catch(function () {
          document.getElementById('wizVoiceErr').textContent = t(lang, 'voiceFailed');
        });
      });
    }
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
          box.innerHTML = '<p class="stat-meta">' + esc(res.error || 'No locations found.') + '</p>';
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
    var kindKeys = {
      yellow_leaves: 'obsKindYellowLeaves', pest: 'obsKindPest', disease: 'obsKindDisease',
      soil_moisture: 'obsKindSoilMoisture', damage: 'obsKindDamage'
    };
    var kindOptions = Object.keys(kindKeys).map(function (k) {
      return '<option value="' + k + '">' + esc(t(ctx.lang, kindKeys[k])) + '</option>';
    }).join('');
    var html = '<form class="farm-form" id="obsForm">' +
      '<label class="farm-field">' + esc(t(ctx.lang, 'obsAsk')) + '<select name="kind">' + kindOptions + '</select></label>' +
      '<label class="farm-field">' + esc(t(ctx.lang, 'obsDetails')) + '<textarea name="note" rows="3" placeholder="' + esc(t(ctx.lang, 'obsPlaceholder')) + '"></textarea></label>' +
      '<button type="submit" class="btn-primary">' + esc(t(ctx.lang, 'obsSaveAdvice')) + '</button></form>';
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
        Api.generateNotifications(ctx.farmer.id, ctx.lang).finally(function () { ctx.reload(cycle.id); });
      }).catch(function (err) { toast(err.message); });
    });
  }

  function openSoilModal(ctx, cycle) {
    var html = '<form class="farm-form" id="soilForm">' +
      '<div class="farm-form-row">' +
        '<label class="farm-field">Soil Type<input name="soil_type" placeholder="Red loam"></label>' +
        '<label class="farm-field">Verification *<select name="verification_status">' +
          '<option value="verified_lab">Verified Lab / Soil Health Card</option>' +
          '<option value="farmer_reported">Farmer Reported</option>' +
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
      '<button type="submit" class="btn-primary">Save &amp; Re-analyze</button></form>';
    openModal('Soil Health Card / Lab Test', html);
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

  window.RMFarmModals = {
    close: closeModal,
    openCrop: function (ctx) { renderWizard(ctx); },
    openLocation: openLocationModal,
    openObs: openObsModal,
    openSoil: openSoilModal
  };
})();
