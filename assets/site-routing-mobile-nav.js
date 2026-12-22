(()=>{
  // Derive the base from this shared script so root and project-path previews agree.
  const scriptURL=new URL(document.currentScript.src);
  const project=new URL('../',scriptURL).pathname;
  const links=document.querySelectorAll('[data-path]');

  let current=location.pathname;
  if(project!=='/'&&current.startsWith(project)){
    current=current.slice(project.length);
  }else{
    current=current.replace(/^\//,'');
  }

  // Language versions (th/, ru/, he/, fr/, de/): their links were already pointed at the
  // same language by scripts/translations/build-translations.py, so leave them as they are.
  const language=current.match(/^(th|ru|he|fr|de)(\/|$)/);
  if(language){
    current=current.slice(language[0].length);
  }else{
    links.forEach(a=>a.href=project+(a.dataset.path||''));
  }

  current=current.replace(/^\/+|\/+$/g,'');
  if(current.endsWith('/index.html')){
    current=current.slice(0,-11).replace(/\/$/,'');
  }else if(current==='index.html'){
    current='';
  }

  current=(document.body.dataset.navPath||current).replace(/^\/+|\/+$/g,'');
  const nav=document.querySelector('.site-nav');

  if(nav){
    nav.querySelectorAll('[data-path]').forEach(a=>{
      const target=(a.dataset.path||'').replace(/^\/+|\/+$/g,'');

      if(target===current){
        a.setAttribute('aria-current','page');

        const drop=a.closest('.nav-drop');
        const trigger=drop&&drop.querySelector(':scope > button');

        if(trigger){
          trigger.classList.add('nav-section-current');
        }
      }
    });

    const mobileQuery=window.matchMedia('(max-width: 980px)');
    const drops=[...nav.querySelectorAll('.nav-drop')];

    const closeDrops=except=>{
      drops.forEach(drop=>{
        if(drop===except) return;
        drop.classList.remove('nav-open');
        const button=drop.querySelector(':scope > button');
        if(button) button.setAttribute('aria-expanded','false');
      });
    };

    drops.forEach(drop=>{
      const button=drop.querySelector(':scope > button');
      if(!button) return;

      button.setAttribute('aria-expanded','false');

      if(mobileQuery.matches && button.classList.contains('nav-section-current')){
        drop.classList.add('nav-open');
        button.setAttribute('aria-expanded','true');
      }

      button.addEventListener('click',()=>{
        if(!mobileQuery.matches) return;

        const opening=!drop.classList.contains('nav-open');
        closeDrops(drop);

        drop.classList.toggle('nav-open',opening);
        button.setAttribute('aria-expanded',String(opening));
      });
    });

    mobileQuery.addEventListener('change',event=>{
      drops.forEach(drop=>{
        drop.classList.remove('nav-open');
        const button=drop.querySelector(':scope > button');
        if(button) button.setAttribute('aria-expanded','false');
      });

      if(event.matches){
        const currentTrigger=nav.querySelector('.nav-section-current');
        const currentDrop=currentTrigger&&currentTrigger.closest('.nav-drop');

        if(currentDrop&&currentTrigger){
          currentDrop.classList.add('nav-open');
          currentTrigger.setAttribute('aria-expanded','true');
        }
      }
    });
  }

  const lang=document.documentElement.lang;
  const MENU_TEXT={en:['Menu','Close'],th:['เมนู','ปิด'],ru:['Меню','Закрыть'],he:['תפריט','סגירה'],fr:['Menu','Fermer'],de:['Menü','Schließen']};
  const t=document.querySelector('.menu-toggle');
  const n=document.querySelector('.site-nav');

  if(t&&n){
    t.addEventListener('click',()=>{
      const open=n.classList.toggle('open');
      t.setAttribute('aria-expanded',String(open));
      t.textContent=open?(MENU_TEXT[lang]||MENU_TEXT.en)[1]:(MENU_TEXT[lang]||MENU_TEXT.en)[0];
    });
  }

  // Language button: opens a short list of the same page in each language.
  const ls=document.querySelector('.lang-switch');
  if(ls){
    const b=ls.querySelector('button');
    const setOpen=open=>{ls.classList.toggle('open',open);b.setAttribute('aria-expanded',String(open));};
    b.addEventListener('click',e=>{e.stopPropagation();setOpen(!ls.classList.contains('open'));});
    document.addEventListener('click',e=>{if(!ls.contains(e.target))setOpen(false);});
    document.addEventListener('keydown',e=>{if(e.key==='Escape'&&ls.classList.contains('open')){setOpen(false);b.focus();}});
  }
})();
