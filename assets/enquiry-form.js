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
    button.textContent = 'Sending...';
    fetch(ACTION, { method: 'POST', mode: 'no-cors', body: data })
      .then(function () {
        form.innerHTML = '<div class="enquiry-thanks" role="status" tabindex="-1"><h3>Thank you, we have your enquiry</h3>' +
          '<p>The Admissions team will reply by email, usually within two school days.</p></div>';
        form.querySelector('.enquiry-thanks').focus();
      })
      .catch(function () {
        button.disabled = false;
        button.textContent = 'Send enquiry';
        var note = document.getElementById('enquiry-note');
        if (note) note.hidden = false;
        openEmail();
      });
  });
})();
