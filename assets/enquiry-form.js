/* Admissions enquiry form (admissions/admissions-visits/).
   Answers go to the school's Google Form "Enquiries from Website"; a script
   on that form emails each enquiry to admissions@greenacre.ac.th.
   If sending fails, the parent's email app opens with the enquiry instead. */
(function () {
  var form = document.getElementById('enquiry-form');
  if (!form) return;
  var ACTION = 'https://docs.google.com/forms/d/e/1FAIpQLSe3DM1kVMpTr6VV_tzGSJLTVlFVn3zaBAfMb7Rv2_RToziUdg/formResponse';
  var FIELDS = {
    'eq-name': 'entry.1173955770',
    'eq-email': 'entry.34772068',
    'eq-phone': 'entry.783598889',
    'eq-age': 'entry.300205843',
    'eq-year': 'entry.961240149',
    'eq-start': 'entry.837397733',
    'eq-msg': 'entry.384483852'
  };
  var CONSENT = 'entry.64587128';
  // Wording for each language version of the page (see scripts/translations/).
  // What the school receives (the Google Form answers and the email) stays in English.
  var TEXT = {
    en: { sending: 'Sending...', send: 'Send enquiry', thanks: 'Thank you, we have your enquiry', reply: 'The Admissions team will reply by email, usually within two school days.' },
    th: { sending: 'กำลังส่ง...', send: 'ส่งข้อความสอบถาม', thanks: 'ขอบคุณ เราได้รับคำสอบถามของคุณแล้ว', reply: 'ฝ่ายรับสมัครจะตอบกลับทางอีเมล โดยปกติภายในสองวันทำการของโรงเรียน' },
    ru: { sending: 'Отправка...', send: 'Отправить запрос', thanks: 'Спасибо, мы получили ваш запрос', reply: 'Отдел приёма ответит по электронной почте, обычно в течение двух учебных дней.' },
    he: { sending: 'שולחים...', send: 'שליחת הפנייה', thanks: 'תודה, הפנייה שלכם התקבלה', reply: 'צוות ההרשמה ישיב במייל, בדרך כלל תוך שני ימי לימודים.' },
    fr: { sending: 'Envoi...', send: 'Envoyer la demande', thanks: 'Merci, nous avons bien reçu votre demande', reply: 'Le service des admissions vous répondra par e-mail, en général sous deux jours d’école.' },
    de: { sending: 'Wird gesendet...', send: 'Anfrage senden', thanks: 'Vielen Dank, wir haben Ihre Anfrage erhalten', reply: 'Das Aufnahmeteam antwortet per E-Mail, meist innerhalb von zwei Schultagen.' }
  };
  var text = TEXT[document.documentElement.lang] || TEXT.en;
  // Hoped-for start: the next three term starts (January, April, August), worked
  // out from today's date so the choices never go out of date. Each is placed after
  // "As soon as possible"; the school receives the English wording (e.g. "April 2027").
  (function addTermStarts() {
    var select = document.getElementById('eq-start');
    var asap = select && select.options[1];
    if (!asap) return;
    var TERM_MONTHS = [0, 3, 7];
    var lang = document.documentElement.lang || 'en';
    var locale = lang === 'th' ? 'th-TH-u-ca-gregory' : lang;
    var now = new Date();
    var year = now.getFullYear(), starts = [];
    while (starts.length < 3) {
      TERM_MONTHS.forEach(function (month) {
        if (starts.length < 3 && (year > now.getFullYear() || month > now.getMonth())) starts.push(new Date(year, month, 1));
      });
      year++;
    }
    var after = asap.nextSibling;
    starts.forEach(function (date) {
      var option = document.createElement('option');
      option.value = date.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' });
      var month = date.toLocaleDateString(locale, { month: 'long' });
      option.textContent = month.charAt(0).toUpperCase() + month.slice(1) + ' ' + date.getFullYear();
      select.insertBefore(option, after);
    });
  })();

  var value = function (id) { return (document.getElementById(id).value || '').trim(); };

  function openEmail() {
    var lines = [
      'Name: ' + value('eq-name'),
      'Email: ' + value('eq-email'),
      'Phone or WhatsApp: ' + (value('eq-phone') || '-'),
      "Child's age: " + (value('eq-age') || '-'),
      'Year group: ' + value('eq-year'),
      'Hoped-for start: ' + value('eq-start'),
      '',
      value('eq-msg')
    ];
    window.location.href = 'mailto:admissions@greenacre.ac.th' +
      '?subject=' + encodeURIComponent('Admissions enquiry from ' + value('eq-name')) +
      '&body=' + encodeURIComponent(lines.join('\n').trim() + '\n');
  }

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    var button = form.querySelector('button[type=submit]');
    var data = new URLSearchParams();
    Object.keys(FIELDS).forEach(function (id) { data.append(FIELDS[id], value(id)); });
    data.append(CONSENT, 'Agreed');
    button.disabled = true;
    button.textContent = text.sending;
    fetch(ACTION, { method: 'POST', mode: 'no-cors', body: data })
      .then(function () {
        form.innerHTML = '<div class="enquiry-thanks" role="status" tabindex="-1"><h3>' + text.thanks + '</h3>' +
          '<p>' + text.reply + '</p></div>';
        form.querySelector('.enquiry-thanks').focus();
      })
      .catch(function () {
        button.disabled = false;
        button.textContent = text.send;
        var note = document.getElementById('enquiry-note');
        if (note) note.hidden = false;
        openEmail();
      });
  });
})();
