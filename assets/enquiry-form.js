/* Admissions enquiry form (admissions/admissions-visits/).
   Until the school's Google Form is set up, pressing Send opens the
   parent's email app with the enquiry written out to Admissions. */
(function () {
  var form = document.getElementById('enquiry-form');
  if (!form) return;
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    var value = function (id) { return (document.getElementById(id).value || '').trim(); };
    var name = value('eq-name');
    var lines = [
      'Name: ' + name,
      'Email: ' + value('eq-email'),
      'Phone or WhatsApp: ' + (value('eq-phone') || '-'),
      "Child's age: " + (value('eq-age') || '-'),
      'Year group: ' + value('eq-year'),
      'Hoped-for start: ' + value('eq-start'),
      '',
      value('eq-msg')
    ];
    var href = 'mailto:admissions@greenacre.ac.th' +
      '?subject=' + encodeURIComponent('Admissions enquiry from ' + name) +
      '&body=' + encodeURIComponent(lines.join('\n').trim() + '\n');
    var note = document.getElementById('enquiry-note');
    if (note) note.hidden = false;
    window.location.href = href;
  });
})();
