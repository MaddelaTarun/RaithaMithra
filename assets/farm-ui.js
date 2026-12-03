/* Simple, farmer-friendly UI controller for My Farm. */
(function () {
  'use strict';

  var Api = window.RMFarmApi;
  var I18n = window.RMFarmI18n;
  var Modals = window.RMFarmModals;

  var ctx = {
    farmer: null,
    catalog: { crops: [], default_stages: [] },
    crops: [],
    notifications: [],
    selectedCycleId: null,
    lang: 'en',
    reload: reloadAll
  };

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  function t(key, vars) { return I18n.t(ctx.lang, key, vars); }

  function applyFarmI18n() {
    document.querySelectorAll('[data-farm-i18n]').forEach(function (el) {
      el.textContent = t(el.getAttribute('data-farm-i18n'));
    });
  }

  function stagesForCrop(cropKey) {
    var crops = (ctx.catalog && ctx.catalog.crops) || [];
    var match = crops.find(function (item) { return item.id === cropKey; });
    return (match && match.stages) || (ctx.catalog && ctx.catalog.default_stages) || [];
  }

  function selectedCropItem() {
    return ctx.crops.find(function (item) {
      return (item.crop || item).id === ctx.selectedCycleId;
    }) || ctx.crops[0] || null;
  }

  function renderCropCards() {
    var container = document.getElementById('farmCropCards');
    document.getElementById('farmCropCountBadge').textContent = String(ctx.crops.length);
    if (!ctx.crops.length) {
      container.innerHTML = '<div class="farm-empty">' + esc(t('noCrops')) + '</div>';
      return;
    }
    container.innerHTML = ctx.crops.map(function (item) {
      var c = item.crop || item;
      var stages = stagesForCrop(c.crop_key);
      var stageOpts = stages.map(function (s) {
        return '<option value="' + esc(s.key) + '" ' + (s.key === c.stage ? 'selected' : '') + '>' + esc(I18n.stageLabel(ctx.lang, s.key, s.label)) + '</option>';
      }).join('');
      var selected = c.id === ctx.selectedCycleId ? 'is-selected' : '';
      return '<div class="crop-card ' + selected + '" data-cycle-id="' + c.id + '">' +
        '<div class="crop-card-head"><div>' +
          '<h4 class="crop-card-title">' + esc(I18n.cropLabel(ctx.lang, c.crop_key || c.crop_name)) + '</h4>' +
          '<p class="crop-card-sub">' + esc(c.farm_location || c.farm_name || '') + (c.area ? ' · ' + esc(c.area + ' ' + I18n.unitLabel(ctx.lang, c.area_unit || 'acres')) : '') + '</p>' +
        '</div><span class="stage-pill">' + esc(t('daysAfterSowing', { days: item.days_after_sowing })) + '</span></div>' +
        '<p class="crop-card-sub">' + esc(t('sownOn', { date: c.sowing_date })) + '</p>' +
        '<div class="farm-form-row" style="align-items:center">' +
          '<select class="crop-simple-select" data-stage-cycle="' + c.id + '" aria-label="Growth stage">' + stageOpts + '</select>' +
          '<div style="display:flex;gap:6px;justify-content:flex-end">' +
            '<button type="button" class="btn-secondary btn-sm" data-obs-cycle="' + c.id + '">' + esc(t('reportIssue')) + '</button>' +
            '<button type="button" class="btn-secondary btn-sm" data-arch-cycle="' + c.id + '">' + esc(t('archiveCrop')) + '</button>' +
          '</div>' +
        '</div>' +
      '</div>';
    }).join('');
  }

  function renderWeather(weather) {
    var box = document.getElementById('farmWeatherBox');
    if (!ctx.crops.length) {
      box.innerHTML = '<div class="farm-empty">' + esc(t('noWeather')) + '</div>';
      return;
    }
    if (!weather || weather.error) {
      box.innerHTML = '<div class="farm-empty">' + esc((weather && weather.error) || 'Weather unavailable right now.') + '</div>';
      return;
    }
    var cur = weather.current || {};
    var spray = (weather.spray_advice && weather.spray_advice.recommendation) || '';
    box.innerHTML = '<div class="weather-now" style="margin-bottom:10px">' +
      '<span class="weather-temp">' + Math.round(cur.temperature_c || 0) + '<span>°C</span></span>' +
      '<span class="weather-cond"><b>' + esc(weather.location || '') + '</b><span>' + esc(cur.condition || '') + '</span></span>' +
    '</div>' +
    '<ul class="farm-list-compact">' + (weather.daily || []).slice(0, 7).map(function (d) {
      return '<li><b>' + esc(d.date) + '</b>: ' + Math.round(d.temp_max_c || 0) + '°C · Rain ' + (d.precipitation_mm || 0) + ' mm (' + (d.precip_prob_pct || 0) + '%)</li>';
    }).join('') + '</ul>' +
    (spray ? '<p class="stat-meta" style="margin-top:10px">' + esc(spray) + '</p>' : '');
  }

  function renderAdvice(res) {
    var box = document.getElementById('farmAdviceBox');
    var badge = document.getElementById('farmAiModeBadge');
    if (!ctx.crops.length) {
      badge.textContent = t('aiKicker');
      box.innerHTML = '<div class="farm-empty">' + esc(t('noAdvice')) + '</div>';
      return;
    }
    if (!res) {
      box.innerHTML = '<p class="stat-meta">Loading advice...</p>';
      return;
    }
    var isLive = res.mode === 'live_ai';
    badge.textContent = isLive ? t('liveAi') : t('fallbackAi');
    var items = res.advice || [];
    var soilInfo = res.soil_assessment || {};
    var soilBanner = '<div class="advice-card" style="margin-bottom:8px">' +
      '<div class="notif-item-top"><strong>Soil: ' + esc(soilInfo.verified_lab_available ? 'Verified Lab / Soil Health Card' : (soilInfo.farmer_reported_available ? 'Farmer Reported (Unverified)' : 'Unknown')) + '</strong>' +
      '<button type="button" class="btn-secondary btn-sm" id="adviceAddSoilBtn">+ Soil Test</button></div>' +
      '<p class="stat-meta">' + esc(soilInfo.status_note || '') + '</p>' +
      (res.analyzed_at ? '<p class="stat-meta">Analyzed: ' + esc(res.analyzed_at) + (res.data_sources && res.data_sources.length ? ' · Sources: ' + esc(res.data_sources.join(', ')) : '') + '</p>' : '') +
    '</div>';
    if (!items.length) {
      box.innerHTML = soilBanner + '<div class="farm-empty">' + esc(res.ai_error || 'No advice available.') + '</div>';
      var sb0 = document.getElementById('adviceAddSoilBtn');
      if (sb0) sb0.addEventListener('click', function () { var it = selectedCropItem(); if (it) Modals.openSoil(ctx, it.crop || it); });
      return;
    }
    box.innerHTML = soilBanner + (res.ai_error && !isLive ? '<p class="stat-meta">' + esc(res.ai_error) + '</p>' : '') +
      items.map(function (a, i) {
        var src = (a.source_urls && a.source_urls[0]) ? '<a class="link-btn" href="' + esc(a.source_urls[0]) + '" target="_blank" rel="noopener noreferrer">Source</a>' : '';
        var what = a.what || a.action || '';
        var why = a.why || a.reason || '';
        return '<div class="advice-card">' +
          '<div class="notif-item-top"><strong>' + esc(a.title) + '</strong>' +
            '<button type="button" class="btn-secondary btn-sm" data-speak-advice="' + i + '">' + esc(t('playAlert')) + '</button>' +
          '</div>' +
          '<p><b>' + esc(t('whatDo')) + ':</b> ' + esc(what) + '</p>' +
          '<p class="stat-meta"><b>' + esc(t('whyNow')) + ':</b> ' + esc(why) + '</p>' +
          (a.how ? '<p class="stat-meta"><b>' + esc(t('howDo')) + ':</b> ' + esc(a.how) + '</p>' : '') +
          (a.when ? '<p class="stat-meta"><b>' + esc(t('whenDo')) + ':</b> ' + esc(a.when) + '</p>' : '') +
          (a.avoid ? '<p class="stat-meta"><b>' + esc(t('avoidDo')) + ':</b> ' + esc(a.avoid) + '</p>' : '') +
          src +
        '</div>';
      }).join('');
    box._adviceItems = items;
    var sb = document.getElementById('adviceAddSoilBtn');
    if (sb) sb.addEventListener('click', function () { var it = selectedCropItem(); if (it) Modals.openSoil(ctx, it.crop || it); });
  }

  function renderNotifications() {
    var list = document.getElementById('farmNotifList');
    var active = ctx.notifications.filter(function (n) {
      return n.status === 'pending' || n.status === 'scheduled';
    });
    if (!active.length) {
      list.innerHTML = '<div class="farm-empty">' + esc(t('noNotifs')) + '</div>';
      return;
    }
    list.innerHTML = active.map(function (n) {
      var cls = n.priority === 'high' ? 'is-high' : '';
      return '<div class="notif-item ' + cls + '" data-nid="' + esc(n.notification_id) + '">' +
        '<div class="notif-item-top"><strong>' + esc(n.title) + '</strong><span class="badge">' + esc(n.priority === 'high' ? t('highPriority') : n.category.replace('_', ' ')) + '</span></div>' +
        '<p>' + esc(n.message) + '</p>' +
        '<div class="notif-actions">' +
          '<button type="button" data-nact="play">🔊 ' + esc(t('playAlert')) + '</button>' +
          '<button type="button" data-nact="read">' + esc(t('markRead')) + '</button>' +
          '<button type="button" data-nact="complete">' + esc(t('markDone')) + '</button>' +
        '</div></div>';
    }).join('');
  }

  function loadSelectedWeatherAndAdvice(forceWeather) {
    var item = selectedCropItem();
    if (!item) { renderWeather(null); renderAdvice(null); return Promise.resolve(); }
    var c = item.crop || item;
    renderAdvice(null);
    return Promise.all([
      Api.getWeather(c.field_id, ctx.farmer.id, Boolean(forceWeather)).then(renderWeather),
      Api.getAdvice(c.id, ctx.farmer.id, ctx.lang, Boolean(forceWeather)).then(renderAdvice).catch(function () { renderAdvice({ mode: 'fallback_advisory', advice: [] }); })
    ]);
  }

  function reloadAll(selectId) {
    if (!ctx.farmer) return Promise.resolve();
    if (selectId !== undefined) ctx.selectedCycleId = selectId;
    return Promise.all([
      Api.listCycles(ctx.farmer.id, false),
      Api.listNotifications(ctx.farmer.id),
      Api.notificationHistory(ctx.farmer.id)
    ]).then(function (res) {
      ctx.crops = res[0].crops || [];
      ctx.notifications = res[1].notifications || [];
      var history = res[2].history || [];
      if (!ctx.selectedCycleId && ctx.crops.length) ctx.selectedCycleId = (ctx.crops[0].crop || ctx.crops[0]).id;
      renderCropCards();
      renderNotifications();
      if (window.RMFarmNotifs) window.RMFarmNotifs.render(ctx, !ctx._initialPopupChecked);
      ctx._initialPopupChecked = true;
      document.getElementById('farmNotifHistory').innerHTML = history.slice(0, 8).map(function (h) {
        return '<div>' + esc(h.notification_id + ' · ' + h.action + ' · ' + h.at) + '</div>';
      }).join('') || '<div>No history yet.</div>';
      return loadSelectedWeatherAndAdvice(false);
    });
  }

  function init() {
    if (window.RMApp && window.RMApp.getLang) ctx.lang = window.RMApp.getLang();
    applyFarmI18n();

    Promise.all([Api.getCatalog(), Api.ensureFarmer(ctx.lang)]).then(function (res) {
      ctx.catalog = res[0];
      ctx.farmer = res[1];
      if (window.RMFarmNotifs) window.RMFarmNotifs.bind(ctx);
      return Api.generateNotifications(ctx.farmer.id, ctx.lang).catch(function () {}).then(function () {
        return reloadAll();
      });
    }).catch(function () {});

    setInterval(function () {
      if (ctx.farmer) reloadAll();
    }, 60000);

    document.getElementById('farmAddCropBtn').addEventListener('click', function () { Modals.openCrop(ctx, 'manual'); });
    document.getElementById('farmVoiceAddBtn').addEventListener('click', function () { Modals.openCrop(ctx, 'voice'); });
    document.getElementById('farmRefreshWeatherBtn').addEventListener('click', function () { loadSelectedWeatherAndAdvice(true); });
    document.getElementById('farmRefreshAdviceBtn').addEventListener('click', function () { loadSelectedWeatherAndAdvice(true); });
    document.getElementById('farmChangeLocBtn').addEventListener('click', function () {
      var item = selectedCropItem();
      if (item) Modals.openLocation(ctx, (item.crop || item).farm_id);
    });
    document.getElementById('farmRefreshAlertsBtn').addEventListener('click', function () {
      Api.generateNotifications(ctx.farmer.id, ctx.lang).then(function () { return reloadAll(); });
    });
    document.getElementById('farmModalClose').addEventListener('click', Modals.close);
    document.getElementById('farmModalBackdrop').addEventListener('click', function (e) {
      if (e.target.id === 'farmModalBackdrop') Modals.close();
    });

    document.getElementById('farmCropCards').addEventListener('change', function (e) {
      var sel = e.target.closest('[data-stage-cycle]');
      if (!sel) return;
      var cid = Number(sel.getAttribute('data-stage-cycle'));
      Api.updateStage(cid, ctx.farmer.id, { stage: sel.value }).then(function () { return reloadAll(cid); });
    });

    document.getElementById('farmCropCards').addEventListener('click', function (e) {
      var obsBtn = e.target.closest('[data-obs-cycle]');
      if (obsBtn) {
        var cid = Number(obsBtn.getAttribute('data-obs-cycle'));
        var item = ctx.crops.find(function (x) { return (x.crop || x).id === cid; });
        if (item) Modals.openObs(ctx, item.crop || item);
        return;
      }
      var archBtn = e.target.closest('[data-arch-cycle]');
      if (archBtn) {
        var aid = Number(archBtn.getAttribute('data-arch-cycle'));
        Api.archiveCycle(aid, ctx.farmer.id).then(function () { ctx.selectedCycleId = null; return reloadAll(); });
        return;
      }
      if (e.target.closest('select')) return;
      var card = e.target.closest('.crop-card');
      if (card) {
        ctx.selectedCycleId = Number(card.getAttribute('data-cycle-id'));
        renderCropCards();
        loadSelectedWeatherAndAdvice(false);
      }
    });

    document.getElementById('farmAdviceBox').addEventListener('click', function (e) {
      var btn = e.target.closest('[data-speak-advice]');
      if (!btn) return;
      var items = document.getElementById('farmAdviceBox')._adviceItems || [];
      var item = items[Number(btn.getAttribute('data-speak-advice'))];
      if (item && window.RMApp && window.RMApp.speak) {
        window.RMApp.speak(item.title + '. ' + (item.what || item.action || ''), ctx.lang, btn);
      }
    });

    document.getElementById('farmNotifList').addEventListener('click', function (e) {
      var btn = e.target.closest('[data-nact]');
      if (!btn) return;
      var nid = btn.closest('.notif-item').getAttribute('data-nid');
      var act = btn.getAttribute('data-nact');
      if (act === 'play') {
        var n = ctx.notifications.find(function (x) { return x.notification_id === nid; });
        if (n && window.RMApp && window.RMApp.speak) {
          window.RMApp.speak(n.title + '. ' + n.message, ctx.lang || n.language, btn);
        }
        return;
      }
      Api.actNotification(nid, ctx.farmer.id, act, 60).then(function () { return reloadAll(); });
    });

    document.addEventListener('rm:langchange', function (e) {
      ctx.lang = (e.detail && e.detail.lang) || 'en';
      applyFarmI18n();
      if (ctx.farmer) {
        Api.generateNotifications(ctx.farmer.id, ctx.lang).catch(function () { }).finally(function () {
          reloadAll();
          if (ctx.selectedCycleId) loadSelectedWeatherAndAdvice(false);
        });
      } else {
        reloadAll();
      }
    });
    document.addEventListener('rm:chatfarmupdate', function () { reloadAll(); });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
