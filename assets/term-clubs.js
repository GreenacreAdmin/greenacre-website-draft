/* Filters only the fixed HTML catalogue. No document fetch or automatic refresh. */
(() => {
  // Wording for each language version of the page (see scripts/translations/).
  const ruPlural = (n, one, few, many) => (n % 10 === 1 && n % 100 !== 11) ? one : (n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 >= 20)) ? few : many;
  const WORDS = {
    en: { clubs: n => n === 1 ? 'club' : 'clubs', sessions: n => `${n} club ${n === 1 ? 'session' : 'sessions'}`, for: ' for ', on: ' on ' },
    th: { clubs: () => 'ชมรม', sessions: n => `${n} รอบชมรม`, for: ' สำหรับ ', on: ' ' },
    ru: { clubs: n => ruPlural(n, 'кружок', 'кружка', 'кружков'), sessions: n => `${n} ${ruPlural(n, 'занятие', 'занятия', 'занятий')}`, for: ', ', on: ', ' },
    he: { clubs: n => n === 1 ? 'חוג' : 'חוגים', sessions: n => n === 1 ? 'מפגש חוג אחד' : `${n} מפגשי חוגים`, for: ' עבור ', on: ' ב' },
    fr: { clubs: n => n <= 1 ? 'club' : 'clubs', sessions: n => `${n} ${n <= 1 ? 'séance' : 'séances'} de club`, for: ' pour ', on: ' le ', lowerDay: true },
    de: { clubs: n => n === 1 ? 'Club' : 'Clubs', sessions: n => `${n} ${n === 1 ? 'Clubtermin' : 'Clubtermine'}`, for: ' für ', on: ' am ' }
  };
  const words = WORDS[document.documentElement.lang] || WORDS.en;
  const form = document.getElementById('clubs-filters');
  if (!form) return;
  const year = document.getElementById('club-year');
  const day = document.getElementById('club-day');
  const activity = document.getElementById('club-activity');
  const dayLinks = [...document.querySelectorAll('[data-day-link]')];
  const groups = [...document.querySelectorAll('.clubs-day')];
  const status = document.getElementById('club-results');
  const empty = document.getElementById('clubs-empty');
  function filterClubs() {
    let total = 0;
    groups.forEach(group => {
      let count = 0;
      group.querySelectorAll('.term-club').forEach(club => {
        const matches = (year.value === 'all' || club.dataset.years.split(',').includes(year.value)) &&
          (day.value === 'all' || group.dataset.day === day.value) &&
          (activity.value === 'all' || club.dataset.activity === activity.value);
        club.hidden = !matches;
        if (matches) count++;
      });
      group.hidden = count === 0;
      group.querySelector('.day-count').textContent = `${count} ${words.clubs(count)}`;
      total += count;
      const link = dayLinks.find(l => l.dataset.dayLink === group.dataset.day);
      if (link) link.hidden = count === 0;
    });
    const dayName = day.selectedOptions[0].textContent;
    const selection = year.value === 'all' ? '' : `${words.for}${year.selectedOptions[0].textContent}`;
    const selectedDay = day.value === 'all' ? '' : `${words.on}${words.lowerDay ? dayName.toLowerCase() : dayName}`;
    const selectedActivity = activity.value === 'all' ? '' : ` (${activity.selectedOptions[0].textContent})`;
    status.textContent = `${words.sessions(total)}${selection}${selectedDay}${selectedActivity}`;
    empty.hidden = total !== 0;
  }
  form.hidden = false;
  form.addEventListener('change', filterClubs);
  form.addEventListener('submit', event => event.preventDefault());
  form.addEventListener('reset', event => {
    event.preventDefault();
    year.value = 'all';
    day.value = 'all';
    activity.value = 'all';
    filterClubs();
  });
  filterClubs();
  // Highlight the day button for the day currently in view.
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (!entry.isIntersecting) return;
        dayLinks.forEach(l => l.setAttribute('aria-current', String(l.dataset.dayLink === entry.target.dataset.day)));
      });
    }, { rootMargin: '-150px 0px -60% 0px' });
    groups.forEach(group => observer.observe(group));
  }
})();
