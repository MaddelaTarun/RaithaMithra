/* Notification Bell, Bottom Bar, and Launch Popup controller. */
(function () {
  'use strict';

  var Api = window.RMFarmApi;
  var I18n = window.RMFarmI18n;
  var popupShownForSession = false;

  function t(lang, key) {
    return I18n ? I18n.t(lang, key) : key;
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  function isUnread(n) {
    return n.status === 'pending' || n.status === 'scheduled';
  }

  function isDuePending(n) {
    if (!isUnread(n)) return false;
    if (!n.snoozed_until) return true;
    var ts = Date.parse(n.snoozed_until);
    return isNaN(ts) || ts <= Date.now();
  }

  function shortTime(iso) {
    if (!iso) return '';
    try {
      return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } catch (e) { return ''; }
  }

  function speakNotif(n, lang, btn) {
    if (!n || !window.RMApp || !window.RMApp.speak) return;
    window.RMApp.speak(n.title + '. ' + n.message, lang || n.language || 'en', btn);
  }

  function renderBell(ctx) {
    var badge = document.getElementById('notifBellBadge');
    var listEl = document.getElementById('notifDropdownList');
    if (!badge || !listEl) return;

    var unread = ctx.notifications.filter(isUnread);
    badge.textContent = String(unread.length);
    badge.hidden = unread.length === 0;

    if (!unread.length) {
      listEl.innerHTML = '<div class="farm-empty">' + esc(t(ctx.lang, 'noNotifs')) + '</div>';
      return;
    }

    listEl.innerHTML = unread.slice(0, 10).map(function (n) {
      var cls = n.priority === 'high' ? 'is-high' : '';
      return '<div class="notif-dd-item ' + cls + '" data-nid="' + esc(n.notification_id) + '">' +
        '<div class="notif-dd-row">' +
          '<strong>' + esc(n.title) + '</strong>' +
          '<span class="stat-meta">' + esc(shortTime(n.created_at)) + (n.priority === 'high' ? ' · ' + esc(t(ctx.lang, 'highPriority')) : '') + '</span>' +
        '</div>' +
        '<p class="notif-dd-msg">' + esc(n.message) + '</p>' +
        '<div class="notif-actions">' +
          '<button type="button" data-dd-act="play" aria-label="' + esc(t(ctx.lang, 'playAlert')) + '">🔊 ' + esc(t(ctx.lang, 'playAlert')) + '</button>' +
          '<button type="button" data-dd-act="read">' + esc(t(ctx.lang, 'markRead')) + '</button>' +
          '<button type="button" data-dd-act="details">' + esc(t(ctx.lang, 'details')) + '</button>' +
        '</div>' +
      '</div>';
    }).join('');
  }

  function renderBottomBar(ctx) {
    var bar = document.getElementById('farmBottomNotifBar');
    if (!bar) return;
    var due = ctx.notifications.filter(isDuePending);
    var top = due.find(function (n) { return n.priority === 'high'; }) || due[0];
    if (!top) {
      bar.hidden = true;
      bar.innerHTML = '';
      return;
    }
    bar.hidden = false;
    bar.innerHTML = '<div class="notif-bottom-info">' +
      '<strong>' + esc(top.title) + '</strong>' +
      '<span>' + esc(top.message) + '</span>' +
    '</div>' +
    '<div class="notif-bottom-actions" data-nid="' + esc(top.notification_id) + '">' +
      '<button type="button" class="btn-secondary btn-sm" data-bar-act="play">🔊 ' + esc(t(ctx.lang, 'playAlert')) + '</button>' +
      '<button type="button" class="btn-secondary btn-sm" data-bar-act="complete">' + esc(t(ctx.lang, 'markDone')) + '</button>' +
      '<button type="button" class="btn-secondary btn-sm" data-bar-act="dismiss">' + esc(t(ctx.lang, 'dismiss')) + '</button>' +
    '</div>';
  }

  function renderPopup(ctx) {
    if (popupShownForSession) return;
    var due = ctx.notifications.filter(isDuePending);
    if (!due.length) return;
    popupShownForSession = true;

    var backdrop = document.getElementById('notifPopupBackdrop');
    var body = document.getElementById('notifPopupBody');
    if (!backdrop || !body) return;

    body.innerHTML = '<div class="notif-popup-list">' + due.slice(0, 4).map(function (n) {
      return '<div class="notif-popup-item" data-nid="' + esc(n.notification_id) + '">' +
        '<div class="notif-dd-row"><strong>' + esc(n.title) + '</strong><span class="badge">' + esc(n.priority === 'high' ? t(ctx.lang, 'highPriority') : n.priority) + '</span></div>' +
        '<p>' + esc(n.message) + '</p>' +
        '<div class="notif-actions">' +
          '<button type="button" data-pop-act="play">🔊 ' + esc(t(ctx.lang, 'playAlert')) + '</button>' +
          '<button type="button" data-pop-act="read">' + esc(t(ctx.lang, 'markRead')) + '</button>' +
          '<button type="button" data-pop-act="snooze">' + esc(t(ctx.lang, 'remindLater')) + '</button>' +
        '</div>' +
      '</div>';
    }).join('') + '</div>';
    backdrop.hidden = false;
  }

  function bind(ctx) {
    var bellBtn = document.getElementById('notifBellBtn');
    var dropdown = document.getElementById('notifBellDropdown');
    var markAllBtn = document.getElementById('notifMarkAllReadBtn');
    var popupBackdrop = document.getElementById('notifPopupBackdrop');
    var popupClose = document.getElementById('notifPopupClose');

    bellBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = dropdown.hidden;
      dropdown.hidden = !open;
      bellBtn.setAttribute('aria-expanded', String(open));
    });

    document.addEventListener('click', function (e) {
      if (!dropdown.hidden && !e.target.closest('#notifBellWrap')) {
        dropdown.hidden = true;
        bellBtn.setAttribute('aria-expanded', 'false');
      }
    });

    markAllBtn.addEventListener('click', function () {
      var unread = ctx.notifications.filter(isUnread);
      if (!unread.length) return;
      Promise.all(unread.map(function (n) {
        return Api.actNotification(n.notification_id, ctx.farmer.id, 'read', 60);
      })).then(function () { return ctx.reload(); });
    });

    document.getElementById('notifDropdownList').addEventListener('click', function (e) {
      var btn = e.target.closest('[data-dd-act]');
      if (!btn) return;
      var nid = btn.closest('.notif-dd-item').getAttribute('data-nid');
      var act = btn.getAttribute('data-dd-act');
      var n = ctx.notifications.find(function (x) { return x.notification_id === nid; });
      if (act === 'play') { speakNotif(n, ctx.lang, btn); return; }
      if (act === 'details') {
        dropdown.hidden = true;
        bellBtn.setAttribute('aria-expanded', 'false');
        var el = document.getElementById('farmNotifList');
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
        return;
      }
      Api.actNotification(nid, ctx.farmer.id, act, 60).then(function () { return ctx.reload(); });
    });

    document.getElementById('farmBottomNotifBar').addEventListener('click', function (e) {
      var btn = e.target.closest('[data-bar-act]');
      if (!btn) return;
      var nid = btn.closest('.notif-bottom-actions').getAttribute('data-nid');
      var act = btn.getAttribute('data-bar-act');
      var n = ctx.notifications.find(function (x) { return x.notification_id === nid; });
      if (act === 'play') { speakNotif(n, ctx.lang, btn); return; }
      Api.actNotification(nid, ctx.farmer.id, act, 60).then(function () { return ctx.reload(); });
    });

    document.getElementById('notifPopupBody').addEventListener('click', function (e) {
      var btn = e.target.closest('[data-pop-act]');
      if (!btn) return;
      var item = btn.closest('.notif-popup-item');
      var nid = item.getAttribute('data-nid');
      var act = btn.getAttribute('data-pop-act');
      var n = ctx.notifications.find(function (x) { return x.notification_id === nid; });
      if (act === 'play') { speakNotif(n, ctx.lang, btn); return; }
      Api.actNotification(nid, ctx.farmer.id, act, 60).then(function () {
        item.remove();
        if (!document.getElementById('notifPopupBody').querySelector('.notif-popup-item')) {
          popupBackdrop.hidden = true;
        }
        return ctx.reload();
      });
    });

    popupClose.addEventListener('click', function () { popupBackdrop.hidden = true; });
    popupBackdrop.addEventListener('click', function (e) {
      if (e.target.id === 'notifPopupBackdrop') popupBackdrop.hidden = true;
    });
  }

  window.RMFarmNotifs = {
    bind: bind,
    render: function (ctx, checkPopup) {
      renderBell(ctx);
      renderBottomBar(ctx);
      if (checkPopup) renderPopup(ctx);
    }
  };
})();
