/* ==========================================================================
   목포평화교회 공식 홈페이지 스크립트
   - data/news.json 및 data/bulletin.json 동적 로딩
   - 교회 소식 카테고리 필터 & 상세 모달
   - 큰 글씨 모드 토글, 모바일 메뉴, 하단 탭바 활성 표시, 주소 복사
   ========================================================================== */

(function () {
  'use strict';

  const FALLBACK_NEWS = [
    {
      id: 'news-2027-01-01',
      category: '기도회',
      title: '2027년 신년 특별새벽기도회 안내',
      date: '2027-01-04',
      period: '2027년 1월 4일(월) ~ 8일(금) 새벽 5:30',
      location: '목포평화교회 본당',
      summary: '2027년 새해를 말씀과 기도로 여는 신년 특별새벽기도회가 1월 4일(월)부터 8일(금)까지 진행됩니다.',
      content: '사랑하는 목포평화교회 성도 여러분, 2027년 새해를 말씀과 기도로 시작하는 신년 특별새벽기도회에 여러분을 초대합니다.\n\n■ 주제: 성령충만! 은혜충만!\n■ 일시: 2027년 1월 4일(월) ~ 1월 8일(금), 매일 새벽 5시 30분\n■ 장소: 목포평화교회 본당\n■ 말씀: 김현성 담임목사\n\n한 해의 첫 시간을 주님께 올려드리며, 가정과 교회, 그리고 다음 세대를 위해 함께 기도하는 은혜의 자리에 온 성도님들의 많은 참여를 바랍니다.'
    },
    {
      id: 'news-2027-01-02',
      category: '공지',
      title: '2027년 사무총회 공고',
      date: '2027-01-03',
      period: '2027년 1월 3일(주일) 오후 2:30',
      location: '목포평화교회 본당',
      summary: '2027년 정기 사무총회가 1월 3일 주일 오후 2시 30분 본당에서 열립니다. 세례교인 성도님들의 참석을 바랍니다.',
      content: '기독교대한성결교회 목포평화교회 2027년 정기 사무총회를 아래와 같이 공고합니다.\n\n■ 일시: 2027년 1월 3일(주일) 오후 2시 30분\n■ 장소: 목포평화교회 본당\n■ 대상: 본 교회 세례교인(입교인)\n■ 주요 안건:\n  1. 2026년 각 부서 사역 보고\n  2. 2027년 교회 주요 사역 계획 및 비전 나눔\n  3. 기타 교회 발전을 위한 안건'
    },
    {
      id: 'news-2027-01-03',
      category: '행사',
      title: '신년예배 및 성경일독 시상 안내',
      date: '2027-01-03',
      period: '2027년 1월 3일(주일) 오전 11:00 주일예배 중',
      location: '목포평화교회 본당',
      summary: '2027년 신년감사예배와 함께 지난 한 해 말씀을 완독하신 성도님들을 위한 성경일독 시상이 진행됩니다.',
      content: '2027년 첫 주일을 맞아 신년감사예배 및 성경일독 시상식을 진행합니다.\n\n■ 일시: 2027년 1월 3일(주일) 오전 11시 주일예배 중\n■ 장소: 목포평화교회 본당\n■ 내용:\n  - 2027년 표어 \'성령충만! 은혜충만!\' 선포 및 신년 말씀\n  - 2026년 성경일독 완독 성도 시상 및 격려\n  - 2027년 성경통독표 배부'
    }
  ];

  const FALLBACK_BULLETINS = [
    {
      id: 'bulletin-2026-12-27',
      date: '2026-12-27',
      displayDate: '2026년 12월 27일',
      volume: '통권 49권 제52호',
      title: '2026년 송년주일예배 주보',
      sermonTitle: '하나님은 왜 5M 앞만 비추실까?',
      scripture: '요 1:5, 9 / 시 119:105',
      preacher: '김현성 담임목사',
      pdfUrl: 'bulletins/2026-12-27.pdf',
      isLatest: true
    },
    {
      id: 'bulletin-2026-12-20',
      date: '2026-12-20',
      displayDate: '2026년 12월 20일',
      volume: '통권 49권 제51호',
      title: '성탄감사·대림절 주일예배 주보',
      sermonTitle: '빛으로 오신 예수님 4 사랑의 빛',
      scripture: '눅 2:8-14, 요일 4:18',
      preacher: '김현성 담임목사',
      pdfUrl: 'bulletins/2026-12-20.pdf',
      isLatest: false
    },
    {
      id: 'bulletin-2026-12-13',
      date: '2026-12-13',
      displayDate: '2026년 12월 13일',
      volume: '통권 49권 제50호',
      title: '주일예배 주보',
      sermonTitle: '빛으로 오신 예수님 3 기쁨의 빛',
      scripture: '습 3:14-17',
      preacher: '김현성 담임목사',
      pdfUrl: 'bulletins/2026-12-13.pdf',
      isLatest: false
    }
  ];

  const FALLBACK_VIDEOS = {
    channelUrl: 'https://www.youtube.com/@%ED%8F%89%EB%A7%A4%EB%AC%B5',
    featuredSermon: {
      videoId: 'DaNt-KkZVqc',
      badge: '최신 주일 설교',
      date: '2026년 12월 27일 송년주일예배',
      title: '하나님은 왜 5M 앞만 비추실까?',
      scripture: '요한복음 1:5, 9 / 시편 119:105',
      preacher: '김현성 담임목사',
      excerpt: '“주의 말씀은 내 발에 등이요 내 길에 빛이니이다.”\n먼 미래 전체가 보이지 않아 두려울 때에도, 하나님은 오늘 우리가 한 걸음 내딛기에 충분한 빛을 말씀으로 비추어 주십니다. 새해의 첫걸음을 주님의 빛에 의지해 걸어가는 은혜를 나눕니다.'
    },
    meditations: [
      {
        videoId: '89PzNbvmgpM',
        date: '2026-12-17',
        label: '이사야 22장 · 5분 묵상',
        title: '잠깐 잊으려고 켠 스마트폰, 끄고 나면 왜 더 공허할까요?',
        summary: '세상의 위로로 채워지지 않는 마음의 공허함을 돌아보며, 오직 하나님께 시선을 돌릴 때 찾아오는 참된 안식을 묵상합니다.'
      },
      {
        videoId: 'RqeYcDf2NkI',
        date: '2026-12-16',
        label: '사사기 16:1~3 · 5분 묵상',
        title: '죄를 짓고도 아무 일 없을 때가 가장 위험합니다',
        summary: '영적 무감각에 빠지지 않고 매일의 말씀 앞에서 깨어 회개하며 주님과 동행하는 경건의 삶을 되새깁니다.'
      },
      {
        videoId: '-7E9FvWbaDk',
        date: '2026-12-15',
        label: '이사야 21장 · 5분 묵상',
        title: '끝이 보이지 않는 터널을 지날 때, 진짜 필요한 한 가지',
        summary: '막막하고 어두운 시기를 지나고 있을 때, 파수꾼처럼 기도의 자리를 지키며 하나님의 때를 기다리는 믿음을 나눕니다.'
      }
    ]
  };

  const FALLBACK_HOME_BULLETIN = {
    basisDate: '2027년 1월 3일 주보 기준',
    prayerTitle: '1월 중보기도제목',
    prayers: [
      '교회 설립 50주년 희년의 해를 감사로 열며, 지난 반세기의 은혜를 기억하고 새 역사를 꿈꾸게 하소서.',
      "'성령 충만, 은혜 충만'의 표어처럼, 우리의 말과 행동에서 예수님의 사랑이 흘러나오게 하소서.",
      '추운 겨울, 어르신들과 연약한 성도들의 건강을 지켜주시고 아픈 곳마다 치유해 주소서.',
      '어려운 경제 속에서도 성도들의 일터와 가정을 붙들어 주시고, 염려 대신 평안을 주소서.',
      '우리 교회가 서로의 아픔을 먼저 살피고 보듬어, 지역 이웃들에게 좋은 소문이 나게 하소서.'
    ],
    biblePlanLabel: '1월 1주',
    biblePlan: [
      { day: '월', range: '창 12-14', type: '' },
      { day: '화', range: '창 15-17', type: '' },
      { day: '수', range: '창 18-20', type: '' },
      { day: '목', range: '창 21-23', type: '' },
      { day: '금', range: '창 24-28', type: '' },
      { day: '토', range: '창 29-31', type: 'sat' },
      { day: '일', range: '창 32-34', type: 'sun' }
    ],
    servantsTitle: '1월 예배 섬김 위원',
    servants: {
      weeks: ['1주', '2주', '3주', '4주', '5주'],
      rows: [
        { role: '주일예배', names: ['문태인', '나재철', '문태인', '나재철', '문태인'] },
        { role: '찬양예배', names: ['김진숙', '김향임', '박경숙', '배금란', '백애순'] },
        { role: '수요기도회', names: ['문태인', '박경숙', '배금란', '백애순', '최미숙'] }
      ],
      offeringOfficer: '김향임',
      usher: '장덕순, 노신애',
      cleaning: '토요일 (여전도회 2조)'
    },
    scheduleTitle: '월별 행사 계획 (1·2월)',
    months: [
      {
        label: '2027년 1월',
        items: [
          { day: '3일', text: '성경 일독 시상 · 사무총회(오후 2:30)' },
          { day: '4-8일', text: '신년특별새벽기도회' },
          { day: '11-15일', text: '목회설교 기획주간' },
          { day: '31일', text: '셀예배' }
        ]
      },
      {
        label: '2027년 2월',
        items: [
          { day: '4일', text: '지방회 신년하례예배' },
          { day: '6-9일', text: '설 명절' },
          { day: '14일', text: '성찬식' },
          { day: '16일', text: '지방회' },
          { day: '21일', text: '월례회' },
          { day: '28일', text: '셀예배' }
        ]
      }
    ]
  };

  let allNews = [];
  let allBulletins = [];
  let allPhotos = [];
  let activeCategory = '전체';
  let activeGalleryYear = '2026';
  let allSermons = [];
  let newsPage = 1;
  let bulletinPage = 1;
  let sermonPage = 1;
  const GALLERY_YEARS = ['2026', '2025', '2024', '2023', '2022', '2019', '2018', '2017', '2016', '2015', '2014', '2013'];
  const NEWS_PER_PAGE = 5;
  const BULLETINS_PER_PAGE = 6;
  const SERMONS_PER_PAGE = 9;

  const headerEl = document.getElementById('site-header');
  const mainNavEl = document.getElementById('main-nav');
  const menuToggleBtn = document.getElementById('menu-toggle');
  const fontSizeToggleBtn = document.getElementById('font-size-toggle');
  const newsListEl = document.getElementById('news-list');
  const newsPaginationEl = document.getElementById('news-pagination');
  const bulletinListEl = document.getElementById('bulletin-list');
  const bulletinPaginationEl = document.getElementById('bulletin-pagination');
  const galleryPaginationEl = document.getElementById('gallery-pagination');
  const galleryYearFilterBtns = document.querySelectorAll('#gallery-year-filters .filter-btn');
  const homeSermonCardEl = document.getElementById('home-sermon-card');
  const homeBulletinCardEl = document.getElementById('home-bulletin-card');
  const homeNewsListEl = document.getElementById('home-news-list');
  const pageViews = document.querySelectorAll('.page-view');
  const viewLinks = document.querySelectorAll('[data-view-link]');
  const meditationGridEl = document.getElementById('meditation-grid');
  const recentSermonsGridEl = document.getElementById('recent-sermons-grid');
  const sermonPaginationEl = document.getElementById('sermon-pagination');
  const bibleMasteryGridEl = document.getElementById('bible-mastery-grid');
  const galleryVideoBoxEl = document.getElementById('gallery-video-box');
  const galleryPhotoGridEl = document.getElementById('gallery-photo-grid');
  const photoModalEl = document.getElementById('photo-modal');
  const photoModalImgEl = document.getElementById('photo-modal-img');
  const photoModalCatEl = document.getElementById('photo-modal-cat');
  const photoModalDateEl = document.getElementById('photo-modal-date');
  const photoModalTitleEl = document.getElementById('photo-modal-title');
  const photoModalCaptionEl = document.getElementById('photo-modal-caption');
  const photoModalCloseBtn = document.getElementById('photo-modal-close');
  const sermonPlayerWrapEl = document.getElementById('sermon-player-wrap');
  const sermonBadgeEl = document.getElementById('sermon-badge');
  const sermonDateEl = document.getElementById('sermon-date');
  const sermonTitleEl = document.getElementById('sermon-title');
  const sermonScriptureEl = document.getElementById('sermon-scripture');
  const sermonExcerptEl = document.getElementById('sermon-excerpt');
  const sermonYoutubeLinkEl = document.getElementById('sermon-youtube-link');
  const filterBtns = document.querySelectorAll('.filter-btn');
  const copyAddressBtn = document.getElementById('copy-address-btn');
  const bottomNavItems = document.querySelectorAll('.bottom-nav-item');

  const modalEl = document.getElementById('news-modal');
  const modalCategoryEl = document.getElementById('modal-category');
  const modalDateEl = document.getElementById('modal-date');
  const modalTitleEl = document.getElementById('modal-title');
  const modalInfoStripEl = document.getElementById('modal-info-strip');
  const modalBodyEl = document.getElementById('modal-body');
  const modalCloseBtn = document.getElementById('modal-close-btn');
  const modalConfirmBtn = document.getElementById('modal-confirm-btn');
  const installAppBtn = document.getElementById('install-app-btn');
  const installModalEl = document.getElementById('install-modal');
  const installModalClose = document.getElementById('install-modal-close');
  const installModalOk = document.getElementById('install-modal-ok');
  const toastEl = document.getElementById('toast');
  let deferredInstallPrompt = null;

  function escapeHtml(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatDate(dateStr) {
    return dateStr ? dateStr.replace(/-/g, '.') : '';
  }

  let toastTimer = null;
  function showToast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toastEl.hidden = true;
    }, 2400);
  }

  function initHeaderScroll() {
    window.addEventListener('scroll', () => {
      headerEl.classList.toggle('scrolled', window.scrollY > 18);
    }, { passive: true });
  }

  function initMobileMenu() {
    if (!menuToggleBtn || !mainNavEl) return;

    menuToggleBtn.addEventListener('click', () => {
      const isOpen = mainNavEl.classList.toggle('is-open');
      menuToggleBtn.setAttribute('aria-expanded', String(isOpen));
      menuToggleBtn.setAttribute('aria-label', isOpen ? '메뉴 닫기' : '메뉴 열기');
    });

    mainNavEl.querySelectorAll('.nav-link').forEach((link) => {
      link.addEventListener('click', (e) => {
        if (window.innerWidth <= 960 && link.hasAttribute('data-dd-toggle')) {
          const item = link.closest('.nav-item');
          if (item && !item.classList.contains('is-open')) {
            e.preventDefault();
            e.stopPropagation();
            mainNavEl.querySelectorAll('.nav-item.is-open').forEach((o) => {
              if (o !== item) o.classList.remove('is-open');
            });
            item.classList.add('is-open');
            return;
          }
        }
        mainNavEl.classList.remove('is-open');
        mainNavEl.querySelectorAll('.nav-item.is-open').forEach((o) => o.classList.remove('is-open'));
        menuToggleBtn.setAttribute('aria-expanded', 'false');
      });
    });
  }

  const VALID_VIEWS = ['home', 'sermon', 'bible', 'bulletin', 'news', 'gallery', 'about', 'worship'];

  function switchView(viewName, updateHash = true) {
    const target = VALID_VIEWS.includes(viewName) ? viewName : 'home';

    pageViews.forEach((el) => {
      const isMatch = el.getAttribute('data-view') === target;
      el.hidden = !isMatch;
      el.classList.toggle('is-active', isMatch);
    });

    viewLinks.forEach((link) => {
      const isMatch = link.getAttribute('data-view-link') === target;
      if (link.classList.contains('nav-link') || link.classList.contains('bottom-nav-item')) {
        link.classList.toggle('is-active', isMatch);
      }
    });

    if (mainNavEl && menuToggleBtn) {
      mainNavEl.classList.remove('is-open');
      menuToggleBtn.setAttribute('aria-expanded', 'false');
    }

    if (updateHash && location.hash !== `#${target}`) {
      history.pushState(null, '', `#${target}`);
    }

    window.scrollTo({ top: 0, behavior: 'auto' });
  }

  function initViewRouter() {
    document.addEventListener('click', (e) => {
      const link = e.target.closest('[data-view-link]');
      if (!link) return;
      e.preventDefault();
      const target = link.getAttribute('data-view-link');
      switchView(target, true);
    });

    window.addEventListener('hashchange', () => {
      const hashView = location.hash.replace('#', '');
      switchView(hashView || 'home', false);
    });

    const initialHash = location.hash.replace('#', '');
    switchView(initialHash || 'home', false);
  }

  function initBottomNavActive() {
    // 뷰 라우터에서 활성 상태를 자동 동기화함
  }

  function initFontSizeToggle() {
    if (!fontSizeToggleBtn) return;

    const saved = localStorage.getItem('mph_large_text') === 'true';
    if (saved) {
      document.documentElement.classList.add('large-text');
      fontSizeToggleBtn.setAttribute('aria-pressed', 'true');
    }

    fontSizeToggleBtn.addEventListener('click', () => {
      const isLarge = document.documentElement.classList.toggle('large-text');
      fontSizeToggleBtn.setAttribute('aria-pressed', String(isLarge));
      localStorage.setItem('mph_large_text', String(isLarge));
      showToast(isLarge ? '큰 글씨 모드가 켜졌습니다.' : '기본 글씨 크기로 돌아갔습니다.');
    });
  }

  async function loadJson(url, fallbackData) {
    try {
      const response = await fetch(`${url}?v=${Date.now()}`);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return await response.json();
    } catch (error) {
      console.warn(`[목포평화교회] ${url} 로드 실패, 기본 데이터를 표시합니다.`, error);
      return fallbackData;
    }
  }

  // 공통 페이지네이션 렌더링 (◀ 이전 1 2 3 다음 ▶)
  function renderPagination(container, currentPage, totalItems, perPage, onPageChange) {
    if (!container) return;
    const totalPages = Math.ceil(totalItems / perPage);
    if (totalPages <= 1) {
      container.innerHTML = '';
      return;
    }

    let htmlStr = `<button type="button" class="page-btn" data-page="${currentPage - 1}" ${currentPage === 1 ? 'disabled' : ''}>◀ 이전</button>`;
    for (let p = 1; p <= totalPages; p += 1) {
      htmlStr += `<button type="button" class="page-btn ${p === currentPage ? 'is-active' : ''}" data-page="${p}" aria-current="${p === currentPage ? 'page' : 'false'}">${p}</button>`;
    }
    htmlStr += `<button type="button" class="page-btn" data-page="${currentPage + 1}" ${currentPage === totalPages ? 'disabled' : ''}>다음 ▶</button>`;
    container.innerHTML = htmlStr;

    container.querySelectorAll('.page-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const next = Number(btn.getAttribute('data-page'));
        if (next >= 1 && next <= totalPages && next !== currentPage) {
          onPageChange(next);
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }
      });
    });
  }

  function renderNews() {
    if (!newsListEl) return;

    const filtered = activeCategory === '전체'
      ? allNews
      : allNews.filter((item) => item.category === activeCategory);

    if (!filtered.length) {
      newsListEl.innerHTML = '<p class="empty-text">해당 분류에 등록된 소식이 없습니다.</p>';
      if (newsPaginationEl) newsPaginationEl.innerHTML = '';
      return;
    }

    const start = (newsPage - 1) * NEWS_PER_PAGE;
    const paged = filtered.slice(start, start + NEWS_PER_PAGE);

    newsListEl.innerHTML = paged
      .map((item) => {
        const tagClass = `tag-${escapeHtml(item.category)}`;
        return `
          <button type="button" class="news-item" data-news-id="${escapeHtml(item.id)}">
            <div class="news-item-top">
              <span class="tag ${tagClass}">${escapeHtml(item.category)}</span>
              <span class="news-date">${escapeHtml(formatDate(item.date))}</span>
            </div>
            <h3 class="news-title">${escapeHtml(item.title)}</h3>
            <p class="news-summary">${escapeHtml(item.summary)}</p>
            <span class="news-more">자세히 보기 →</span>
          </button>
        `;
      })
      .join('');

    renderPagination(newsPaginationEl, newsPage, filtered.length, NEWS_PER_PAGE, (p) => {
      newsPage = p;
      renderNews();
    });

    newsListEl.querySelectorAll('.news-item').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = btn.getAttribute('data-news-id');
        const found = allNews.find((n) => n.id === id);
        if (found) openNewsModal(found);
      });
    });

    // 홈 화면 최근 소식 3개 요약 렌더링
    if (homeNewsListEl) {
      const topNews = allNews.slice(0, 3);
      homeNewsListEl.innerHTML = topNews
        .map((item) => `
          <button type="button" class="home-news-row" data-news-id="${escapeHtml(item.id)}">
            <span class="home-news-left">
              <span class="tag tag-${escapeHtml(item.category)}">${escapeHtml(item.category)}</span>
              <span class="home-news-title">${escapeHtml(item.title)}</span>
            </span>
            <span class="news-date">${escapeHtml(formatDate(item.date))}</span>
          </button>
        `)
        .join('');

      homeNewsListEl.querySelectorAll('.home-news-row').forEach((btn) => {
        btn.addEventListener('click', () => {
          const id = btn.getAttribute('data-news-id');
          const found = allNews.find((n) => n.id === id);
          if (found) openNewsModal(found);
        });
      });
    }
  }

  function openNewsModal(item) {
    if (!modalEl) return;

    modalCategoryEl.textContent = item.category;
    modalCategoryEl.className = `tag tag-${item.category}`;
    modalDateEl.textContent = formatDate(item.date);
    modalTitleEl.textContent = item.title;

    const infoLines = [];
    if (item.period) infoLines.push(`<div><strong>일시:</strong> ${escapeHtml(item.period)}</div>`);
    if (item.location) infoLines.push(`<div><strong>장소:</strong> ${escapeHtml(item.location)}</div>`);

    if (infoLines.length > 0) {
      modalInfoStripEl.innerHTML = infoLines.join('');
      modalInfoStripEl.style.display = 'flex';
    } else {
      modalInfoStripEl.style.display = 'none';
    }

    modalBodyEl.textContent = item.content || item.summary || '';
    modalEl.hidden = false;
    document.body.style.overflow = 'hidden';
    modalCloseBtn.focus();
  }

  function closeNewsModal() {
    if (!modalEl) return;
    modalEl.hidden = true;
    document.body.style.overflow = '';
  }

  function initNewsModal() {
    if (!modalEl) return;
    modalCloseBtn.addEventListener('click', closeNewsModal);
    modalConfirmBtn.addEventListener('click', closeNewsModal);
    modalEl.addEventListener('click', (e) => {
      if (e.target === modalEl) closeNewsModal();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !modalEl.hidden) closeNewsModal();
    });
  }

  function initNewsFilters() {
    filterBtns.forEach((btn) => {
      if (btn.closest('#gallery-year-filters')) return;
      btn.addEventListener('click', () => {
        activeCategory = btn.getAttribute('data-category') || '전체';
        newsPage = 1;
        filterBtns.forEach((b) => {
          if (b.closest('#gallery-year-filters')) return;
          const isActive = b === btn;
          b.classList.toggle('is-active', isActive);
          b.setAttribute('aria-selected', String(isActive));
        });
        renderNews();
      });
    });
  }

  function renderBulletins(bulletins) {
    if (!bulletinListEl) return;
    if (Array.isArray(bulletins)) allBulletins = bulletins;

    if (!allBulletins.length) {
      bulletinListEl.innerHTML = '<p class="empty-text">등록된 주보가 없습니다.</p>';
      if (bulletinPaginationEl) bulletinPaginationEl.innerHTML = '';
      return;
    }

    const start = (bulletinPage - 1) * BULLETINS_PER_PAGE;
    const paged = allBulletins.slice(start, start + BULLETINS_PER_PAGE);

    bulletinListEl.innerHTML = paged
      .map((item, idx) => {
        const globalIdx = start + idx;
        const isLatest = item.isLatest || globalIdx === 0;
        const downloadName = `목포평화교회_주보_${item.date || 'bulletin'}.pdf`;

        return `
          <article class="bulletin-card ${isLatest ? 'is-latest' : ''}">
            <div class="bulletin-top">
              ${isLatest ? '<span class="tag tag-gold">이번 주 주보</span>' : '<span class="tag tag-soft">지난 주보</span>'}
              <span class="bulletin-volume">${escapeHtml(item.volume)}</span>
            </div>
            <h3 class="bulletin-date">${escapeHtml(item.displayDate || formatDate(item.date))}</h3>
            <p class="bulletin-sermon">
              <strong>${escapeHtml(item.sermonTitle)}</strong><br />
              <span>${escapeHtml(item.scripture)} · ${escapeHtml(item.preacher || '김현성 담임목사')}</span>
            </p>
            <div class="bulletin-actions">
              <a href="${escapeHtml(item.pdfUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary btn-sm">
                주보 바로보기
              </a>
              <a href="${escapeHtml(item.pdfUrl)}" download="${escapeHtml(downloadName)}" class="btn btn-soft btn-sm">
                PDF 저장
              </a>
            </div>
          </article>
        `;
      })
      .join('');

    renderPagination(bulletinPaginationEl, bulletinPage, allBulletins.length, BULLETINS_PER_PAGE, (p) => {
      bulletinPage = p;
      renderBulletins();
    });

    // 홈 화면 이번 주 주보 1개 요약 렌더링
    if (homeBulletinCardEl && allBulletins[0]) {
      const latest = allBulletins[0];
      const dlName = `목포평화교회_주보_${latest.date || 'bulletin'}.pdf`;
      homeBulletinCardEl.innerHTML = `
        <div class="bulletin-card is-latest">
          <div class="bulletin-top">
            <span class="tag tag-gold">이번 주 주보</span>
            <span class="bulletin-volume">${escapeHtml(latest.volume)}</span>
          </div>
          <h3 class="bulletin-date">${escapeHtml(latest.displayDate || formatDate(latest.date))}</h3>
          <p class="bulletin-sermon">
            <strong>${escapeHtml(latest.sermonTitle)}</strong><br />
            <span>${escapeHtml(latest.scripture)} · ${escapeHtml(latest.preacher || '김현성 담임목사')}</span>
          </p>
          <div class="bulletin-actions">
            <a href="${escapeHtml(latest.pdfUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary btn-sm">주보 바로보기</a>
            <a href="${escapeHtml(latest.pdfUrl)}" download="${escapeHtml(dlName)}" class="btn btn-soft btn-sm">PDF 저장</a>
          </div>
        </div>
      `;
    }
  }

  function initAddressCopy() {
    const btns = document.querySelectorAll('#copy-address-btn, [data-copy-address="true"]');
    const address = '전남 목포시 용당로 17 (산정동) 58744';

    btns.forEach((btn) => {
      btn.addEventListener('click', async () => {
        try {
          if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(address);
          } else {
            const temp = document.createElement('textarea');
            temp.value = address;
            document.body.appendChild(temp);
            temp.select();
            document.execCommand('copy');
            document.body.removeChild(temp);
          }
          showToast('교회 주소가 복사되었습니다.');
        } catch (err) {
          showToast('주소: ' + address);
        }
      });
    });

    document.querySelectorAll('.about-jump-list a[data-scroll-target]').forEach((link) => {
      link.addEventListener('click', (e) => {
        const id = link.getAttribute('data-scroll-target');
        const target = id ? document.getElementById(id) : null;
        if (target) {
          e.preventDefault();
          target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });
  }

  // 유튜브 설교 및 평매묵 렌더링
  function renderVideos(videoData) {
    const data = videoData && videoData.featuredSermon ? videoData : FALLBACK_VIDEOS;
    const sermon = data.featuredSermon;

    if (sermon && sermonPlayerWrapEl) {
      const videoId = sermon.videoId;
      const watchUrl = `https://www.youtube.com/watch?v=${encodeURIComponent(videoId)}`;
      const thumbUrl = `https://i.ytimg.com/vi/${encodeURIComponent(videoId)}/hqdefault.jpg`;

      if (sermonBadgeEl) sermonBadgeEl.textContent = sermon.badge || '최신 주일 설교';
      if (sermonDateEl) sermonDateEl.textContent = sermon.date || '';
      if (sermonTitleEl) sermonTitleEl.textContent = sermon.title || '';
      if (sermonScriptureEl) {
        sermonScriptureEl.textContent = `${sermon.scripture || ''} · ${sermon.preacher || '김현성 담임목사'}`;
      }
      if (sermonExcerptEl) sermonExcerptEl.textContent = sermon.excerpt || '';
      if (sermonYoutubeLinkEl) sermonYoutubeLinkEl.href = watchUrl;

      sermonPlayerWrapEl.innerHTML = `
        <button type="button" class="sermon-thumb-btn" aria-label="${escapeHtml(sermon.title)} 영상 바로 재생">
          <img src="${thumbUrl}" alt="${escapeHtml(sermon.title)} 썸네일" loading="lazy" />
          <div class="sermon-thumb-overlay">
            <span class="play-circle" aria-hidden="true">▶</span>
            <span class="thumb-caption">홈페이지에서 바로 재생하기</span>
          </div>
        </button>
      `;

      const playBtn = sermonPlayerWrapEl.querySelector('.sermon-thumb-btn');
      if (playBtn) {
        playBtn.addEventListener('click', () => {
          sermonPlayerWrapEl.innerHTML = `
            <iframe
              src="https://www.youtube.com/embed/${encodeURIComponent(videoId)}?autoplay=1&rel=0"
              title="${escapeHtml(sermon.title)}"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowfullscreen
            ></iframe>
          `;
        });
      }

      // 홈 화면 최신 설교 카드 렌더링
      if (homeSermonCardEl) {
        homeSermonCardEl.innerHTML = `
          <div class="sermon-player-wrap" id="home-sermon-player">
            <button type="button" class="sermon-thumb-btn" aria-label="${escapeHtml(sermon.title)} 바로 재생">
              <img src="${thumbUrl}" alt="${escapeHtml(sermon.title)} 썸네일" loading="lazy" />
              <div class="sermon-thumb-overlay">
                <span class="play-circle" aria-hidden="true">▶</span>
                <span class="thumb-caption">바로 재생하기</span>
              </div>
            </button>
          </div>
          <h3 class="home-sermon-title">${escapeHtml(sermon.title)}</h3>
          <p class="home-sermon-meta">${escapeHtml(sermon.date || '')} · ${escapeHtml(sermon.scripture || '')} · ${escapeHtml(sermon.preacher || '김현성 담임목사')}</p>
          ${sermon.excerpt ? `<p class="home-sermon-excerpt">${escapeHtml(sermon.excerpt)}</p>` : ''}
          <div class="btn-row">
            <a href="${watchUrl}" target="_blank" rel="noopener noreferrer" class="btn btn-primary">유튜브에서 설교 듣기 ↗</a>
            <a href="https://www.youtube.com/@%ED%8F%89%EB%A7%A4%EB%AC%B5" target="_blank" rel="noopener noreferrer" class="btn btn-soft btn-pmm-inline"><img src="images/pmm-logo.png" alt="" class="btn-pmm-inline-logo" aria-hidden="true" /><span>평매묵 바로가기 ↗</span></a>
          </div>
        `;
        const homePlayBtn = homeSermonCardEl.querySelector('.sermon-thumb-btn');
        const homePlayerBox = document.getElementById('home-sermon-player');
        if (homePlayBtn && homePlayerBox) {
          homePlayBtn.addEventListener('click', () => {
            homePlayerBox.innerHTML = `
              <iframe
                src="https://www.youtube.com/embed/${encodeURIComponent(videoId)}?autoplay=1&rel=0"
                title="${escapeHtml(sermon.title)}"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowfullscreen
              ></iframe>
            `;
          });
        }
      }
    }

    if (recentSermonsGridEl && Array.isArray(data.recentSermons) && data.recentSermons.length) {
      allSermons = data.recentSermons;
      renderSermonPage();
    }

    if (meditationGridEl) {
      const items = Array.isArray(data.meditations) ? data.meditations : FALLBACK_VIDEOS.meditations;
      renderVideoCardGrid(meditationGridEl, items, '5분 묵상');
    }
  }

  function renderVideoCardGrid(container, items, defaultLabel) {
    if (!container) return;
    container.innerHTML = items
      .map((item) => {
        const watchUrl = `https://www.youtube.com/watch?v=${encodeURIComponent(item.videoId)}`;
        const thumbUrl = `https://i.ytimg.com/vi/${encodeURIComponent(item.videoId)}/hqdefault.jpg`;
        return `
          <article class="meditation-card">
            <a href="${watchUrl}" target="_blank" rel="noopener noreferrer" class="meditation-thumb-link" aria-label="${escapeHtml(item.title)} 유튜브에서 보기">
              <img src="${thumbUrl}" alt="${escapeHtml(item.title)} 영상 썸네일" loading="lazy" />
              <span class="meditation-play-badge" aria-hidden="true">▶</span>
            </a>
            <div class="meditation-card-body">
              <div class="meditation-top">
                <span class="tag tag-soft">${escapeHtml(item.label || defaultLabel)}</span>
                <span class="scripture-text">${escapeHtml(formatDate(item.date))}</span>
              </div>
              <h4 class="meditation-title">${escapeHtml(item.title)}</h4>
              <p class="meditation-desc">${escapeHtml(item.summary)}</p>
              <a href="${watchUrl}" target="_blank" rel="noopener noreferrer" class="card-link">
                이 영상 바로 보기 ↗
              </a>
            </div>
          </article>
        `;
      })
      .join('');
  }

  function renderSermonPage() {
    if (!recentSermonsGridEl) return;
    const totalPages = Math.max(1, Math.ceil(allSermons.length / SERMONS_PER_PAGE));
    if (sermonPage > totalPages) sermonPage = totalPages;
    const start = (sermonPage - 1) * SERMONS_PER_PAGE;
    const pageItems = allSermons.slice(start, start + SERMONS_PER_PAGE);
    renderVideoCardGrid(recentSermonsGridEl, pageItems, '주일 설교');

    if (!sermonPaginationEl) return;
    if (totalPages <= 1) {
      sermonPaginationEl.innerHTML = '';
      return;
    }
    let html = `<button type="button" class="page-btn" data-sermon-page="${sermonPage - 1}" ${sermonPage === 1 ? 'disabled' : ''}>◀ 이전</button>`;
    for (let i = 1; i <= totalPages; i++) {
      html += `<button type="button" class="page-btn ${i === sermonPage ? 'is-active' : ''}" data-sermon-page="${i}">${i}</button>`;
    }
    html += `<button type="button" class="page-btn" data-sermon-page="${sermonPage + 1}" ${sermonPage === totalPages ? 'disabled' : ''}>다음 ▶</button>`;
    sermonPaginationEl.innerHTML = html;

    sermonPaginationEl.querySelectorAll('.page-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const next = Number(btn.getAttribute('data-sermon-page'));
        if (next >= 1 && next <= totalPages && next !== sermonPage) {
          sermonPage = next;
          renderSermonPage();
          const anchor = document.getElementById('sermon-archive');
          if (anchor) anchor.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });
  }

  // PWA 서비스 워커 등록 및 앱 설치 버튼 처리
  function initPwaInstall() {
    if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
      navigator.serviceWorker.register('./sw.js').then((reg) => {
        reg.update().catch(() => {});
      }).catch(() => {});
    }

    const isStandalone = window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone === true;
    if (isStandalone && installAppBtn) {
      installAppBtn.hidden = true;
    }

    window.addEventListener('beforeinstallprompt', (e) => {
      e.preventDefault();
      deferredInstallPrompt = e;
      if (installAppBtn) installAppBtn.hidden = false;
    });

    window.addEventListener('appinstalled', () => {
      deferredInstallPrompt = null;
      if (installAppBtn) installAppBtn.hidden = true;
      showToast('목포평화교회 앱이 바탕화면에 설치되었습니다!');
    });

    function openInstallModal() {
      if (!installModalEl) return;
      installModalEl.hidden = false;
      document.body.style.overflow = 'hidden';
    }

    function closeInstallModal() {
      if (!installModalEl) return;
      installModalEl.hidden = true;
      document.body.style.overflow = '';
    }

    if (installAppBtn) {
      installAppBtn.addEventListener('click', async () => {
        if (deferredInstallPrompt) {
          deferredInstallPrompt.prompt();
          const { outcome } = await deferredInstallPrompt.userChoice;
          if (outcome === 'accepted') {
            deferredInstallPrompt = null;
          }
        } else {
          openInstallModal();
        }
      });
    }

    if (installModalClose) installModalClose.addEventListener('click', closeInstallModal);
    if (installModalOk) installModalOk.addEventListener('click', closeInstallModal);
    if (installModalEl) {
      installModalEl.addEventListener('click', (e) => {
        if (e.target === installModalEl) closeInstallModal();
      });
    }
  }

  // 교회 앨범(영상 + 사진 + 라이트박스) 렌더링
  function openPhotoModal(photo) {
    if (!photoModalEl) return;
    photoModalImgEl.src = photo.src;
    photoModalImgEl.alt = photo.title;
    photoModalCatEl.textContent = photo.category || '교회';
    photoModalDateEl.textContent = photo.date || '';
    photoModalTitleEl.textContent = photo.title || '';
    photoModalCaptionEl.textContent = photo.caption || '';
    photoModalEl.hidden = false;
    document.body.style.overflow = 'hidden';
  }

  function closePhotoModal() {
    if (!photoModalEl) return;
    photoModalEl.hidden = true;
    document.body.style.overflow = '';
  }

  function initPhotoModal() {
    if (!photoModalEl) return;
    if (photoModalCloseBtn) photoModalCloseBtn.addEventListener('click', closePhotoModal);
    photoModalEl.addEventListener('click', (e) => {
      if (e.target === photoModalEl) closePhotoModal();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !photoModalEl.hidden) closePhotoModal();
    });
  }

  function renderGallery(galleryData) {
    if (!galleryData) return;
    const vid = galleryData.featuredVideo;
    if (galleryVideoBoxEl && vid) {
      if (vid.videoId) {
        const watchUrl = `https://www.youtube.com/watch?v=${encodeURIComponent(vid.videoId)}`;
        const thumbUrl = `https://i.ytimg.com/vi/${encodeURIComponent(vid.videoId)}/hqdefault.jpg`;
        galleryVideoBoxEl.innerHTML = `
          <article class="gallery-video-card">
            <div class="sermon-player-wrap" id="gallery-video-player">
              <button type="button" class="sermon-thumb-btn" aria-label="${escapeHtml(vid.title)} 바로 재생">
                <img src="${thumbUrl}" alt="${escapeHtml(vid.title)} 썸네일" loading="lazy" />
                <div class="sermon-thumb-overlay">
                  <span class="play-circle" aria-hidden="true">▶</span>
                  <span class="thumb-caption">홈페이지에서 바로 재생하기</span>
                </div>
              </button>
            </div>
            <div>
              <div class="meta-row">
                <span class="tag tag-gold">교회 대표 영상</span>
                <span class="meta-date">${escapeHtml(vid.date || '')}</span>
              </div>
              <h2 class="sermon-title">${escapeHtml(vid.title)}</h2>
              <p class="sermon-excerpt">${escapeHtml(vid.description || '')}</p>
              <a href="${watchUrl}" target="_blank" rel="noopener noreferrer" class="btn btn-primary">유튜브에서 크게 보기 ↗</a>
            </div>
          </article>
        `;
        const gPlay = galleryVideoBoxEl.querySelector('.sermon-thumb-btn');
        const gWrap = document.getElementById('gallery-video-player');
        if (gPlay && gWrap) {
          gPlay.addEventListener('click', () => {
            gWrap.innerHTML = `
              <iframe
                src="https://www.youtube.com/embed/${encodeURIComponent(vid.videoId)}?autoplay=1&rel=0"
                title="${escapeHtml(vid.title)}"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowfullscreen
              ></iframe>
            `;
          });
        }
      } else {
        galleryVideoBoxEl.innerHTML = `
          <article class="gallery-video-card">
            <div class="gallery-video-placeholder">
              <span class="tag tag-gold">COMING SOON</span>
              <strong>${escapeHtml(vid.title)}</strong>
              <span>유튜브 업로드 후 바로 재생되도록 연결될 예정입니다.</span>
            </div>
            <div>
              <div class="meta-row">
                <span class="tag tag-gold">교회 대표 영상</span>
                <span class="meta-date">${escapeHtml(vid.date || '')}</span>
              </div>
              <h2 class="sermon-title">${escapeHtml(vid.title)}</h2>
              <p class="sermon-excerpt">${escapeHtml(vid.description || '')}</p>
            </div>
          </article>
        `;
      }
    }

    if (galleryPhotoGridEl && Array.isArray(galleryData.photos)) {
      allPhotos = galleryData.photos;
      renderGalleryPhotos();
    }
  }

  function setGalleryYear(year, shouldScroll = false) {
    activeGalleryYear = year;
    galleryYearFilterBtns.forEach((b) => {
      const isActive = b.getAttribute('data-year') === activeGalleryYear;
      b.classList.toggle('is-active', isActive);
      b.setAttribute('aria-selected', String(isActive));
    });
    renderGalleryPhotos();
    if (shouldScroll && galleryPhotoGridEl) {
      const filterBar = document.getElementById('gallery-year-filters');
      (filterBar || galleryPhotoGridEl).scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  function renderGalleryPhotos() {
    if (!galleryPhotoGridEl) return;
    const filtered = allPhotos.filter((p) => String(p.year) === activeGalleryYear);

    if (!filtered.length) {
      galleryPhotoGridEl.innerHTML = '<p class="empty-text">해당 연도에 등록된 사진이 없습니다.</p>';
      if (galleryPaginationEl) galleryPaginationEl.innerHTML = '';
      return;
    }

    galleryPhotoGridEl.innerHTML = filtered
      .map((p, idx) => `
        <button type="button" class="gallery-photo-card" data-photo-idx="${idx}">
          <div class="gallery-photo-thumb">
            <img src="${escapeHtml(p.src)}" alt="${escapeHtml(p.title)}" loading="lazy" />
          </div>
          <div class="gallery-photo-body">
            <div class="meditation-top" style="margin-bottom:4px;">
              <span class="tag tag-soft">${escapeHtml(p.category || (p.year + '년'))}</span>
              <span class="scripture-text">${escapeHtml(p.date || '')}</span>
            </div>
            <h3 class="gallery-photo-title">${escapeHtml(p.title)}</h3>
            <p class="gallery-photo-caption">${escapeHtml(p.caption || '')}</p>
          </div>
        </button>
      `)
      .join('');

    galleryPhotoGridEl.querySelectorAll('.gallery-photo-card').forEach((btn) => {
      btn.addEventListener('click', () => {
        const idx = Number(btn.getAttribute('data-photo-idx'));
        if (filtered[idx]) openPhotoModal(filtered[idx]);
      });
    });

    // 하단 연도별 장 이동 버튼 (중복 없이 연도 단추만 표시)
    if (galleryPaginationEl) {
      galleryPaginationEl.innerHTML = GALLERY_YEARS.map((yr) => `
        <button type="button" class="page-btn ${yr === activeGalleryYear ? 'is-active' : ''}" data-jump-year="${yr}">${yr}년</button>
      `).join('');
      galleryPaginationEl.querySelectorAll('.page-btn').forEach((btn) => {
        btn.addEventListener('click', () => {
          const targetYr = btn.getAttribute('data-jump-year');
          if (targetYr && targetYr !== activeGalleryYear) {
            setGalleryYear(targetYr, true);
          }
        });
      });
    }
  }

  function initGalleryYearFilters() {
    galleryYearFilterBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const targetYr = btn.getAttribute('data-year') || '2026';
        setGalleryYear(targetYr, false);
      });
    });
  }

  // 앱 시작 환영 스플래시 (세션당 최초 1회 부드럽게 표시 후 사라짐)
  function initAppSplash() {
    const splashEl = document.getElementById('app-splash');
    if (!splashEl) return;

    if (sessionStorage.getItem('mph_splash_shown') === '1') {
      splashEl.classList.add('is-hidden');
      splashEl.remove();
      return;
    }

    sessionStorage.setItem('mph_splash_shown', '1');
    setTimeout(() => {
      splashEl.classList.add('is-hidden');
      setTimeout(() => splashEl.remove(), 600);
    }, 1350);
  }

  // 성경통달하기 9일 완성 시리즈 렌더링 (영구 박제)
  function renderBibleMastery(bibleData) {
    if (!bibleMasteryGridEl || !bibleData || !Array.isArray(bibleData.episodes)) return;

    bibleMasteryGridEl.innerHTML = bibleData.episodes
      .map((ep) => {
        if (ep.videoId) {
          const watchUrl = `https://www.youtube.com/watch?v=${encodeURIComponent(ep.videoId)}`;
          const thumbUrl = `https://i.ytimg.com/vi/${encodeURIComponent(ep.videoId)}/hqdefault.jpg`;
          return `
            <article class="meditation-card">
              <div class="sermon-player-wrap" data-bible-day="${ep.day}" style="border-radius:0; box-shadow:none;">
                <button type="button" class="sermon-thumb-btn bible-play-btn" data-video-id="${escapeHtml(ep.videoId)}" data-video-title="${escapeHtml(ep.title)}" aria-label="${escapeHtml(ep.title)} 바로 재생">
                  <img src="${thumbUrl}" alt="${escapeHtml(ep.title)} 썸네일" loading="lazy" />
                  <div class="sermon-thumb-overlay">
                    <span class="play-circle" aria-hidden="true" style="width:48px;height:48px;font-size:1rem;">▶</span>
                  </div>
                </button>
              </div>
              <div class="meditation-card-body">
                <div class="meditation-top">
                  <span class="tag tag-gold">제${ep.day}강</span>
                  <span class="scripture-text">${escapeHtml(ep.displayDate || '')}</span>
                </div>
                <h3 class="meditation-title">${escapeHtml(ep.title)}</h3>
                <p class="meditation-desc">${escapeHtml(ep.summary || '')}</p>
                <a href="${watchUrl}" target="_blank" rel="noopener noreferrer" class="card-link">
                  유튜브에서 크게 보기 ↗
                </a>
              </div>
            </article>
          `;
        }

        return `
          <article class="meditation-card">
            <div class="bible-upcoming-thumb">
              <span class="bible-day-badge">제${ep.day}강 · 공개 예정</span>
              <strong>${escapeHtml(ep.title)}</strong>
              <span>${escapeHtml(ep.displayDate || '')} 공개</span>
            </div>
            <div class="meditation-card-body">
              <div class="meditation-top">
                <span class="tag tag-soft">공개 예정</span>
                <span class="scripture-text">${escapeHtml(ep.displayDate || '')}</span>
              </div>
              <h3 class="meditation-title">${escapeHtml(ep.title)}</h3>
              <p class="meditation-desc">${escapeHtml(ep.summary || '')}</p>
            </div>
          </article>
        `;
      })
      .join('');

    bibleMasteryGridEl.querySelectorAll('.bible-play-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const vid = btn.getAttribute('data-video-id');
        const title = btn.getAttribute('data-video-title');
        const wrap = btn.closest('.sermon-player-wrap');
        if (wrap && vid) {
          wrap.innerHTML = `
            <iframe
              src="https://www.youtube.com/embed/${encodeURIComponent(vid)}?autoplay=1&rel=0"
              title="${escapeHtml(title)}"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowfullscreen
            ></iframe>
          `;
        }
      });
    });
  }

  // 연도별 교회 표어 자동 반영 (data/site.json 수정 시 메인 & 교회소개 동시 업데이트)
  function renderSiteConfig(siteData) {
    if (!siteData) return;
    const yr = siteData.mottoYear || '2027';
    const tx = siteData.mottoText || '성령충만! 은혜충만!';
    const sub = siteData.mottoSubtitle || '';

    const heroYr = document.getElementById('hero-motto-year');
    const heroTx = document.getElementById('hero-motto-text');
    const aboutYr = document.getElementById('about-motto-year');
    const aboutTx = document.getElementById('about-motto-text');
    const aboutSub = document.getElementById('about-motto-sub');

    if (heroYr) heroYr.textContent = `${yr} 표어`;
    if (heroTx) heroTx.textContent = tx;
    if (aboutYr) aboutYr.textContent = `${yr}년 교회 표어`;
    if (aboutTx) aboutTx.textContent = tx;
    if (aboutSub && sub) aboutSub.textContent = sub;
  }

  // 홈 주보 요약 (1월 중보기도제목, 성경일독 주간계획, 예배섬김위원, 월별 행사 계획)
  function renderHomeBulletinInfo(hb) {
    if (!hb) return;

    const prayerTitleEl = document.getElementById('home-prayer-title');
    const prayerListEl = document.getElementById('home-prayer-list');
    if (prayerTitleEl && hb.prayerTitle) prayerTitleEl.textContent = hb.prayerTitle;
    if (prayerListEl && Array.isArray(hb.prayers)) {
      prayerListEl.innerHTML = hb.prayers
        .map((p, idx) => `<li><span class="prayer-num">${idx + 1}</span><span>${escapeHtml(p)}</span></li>`)
        .join('');
    }

    const bibleLabelEl = document.getElementById('home-bible-label');
    const bibleGridEl = document.getElementById('home-bible-grid');
    if (bibleLabelEl && hb.biblePlanLabel) bibleLabelEl.textContent = hb.biblePlanLabel;
    if (bibleGridEl && Array.isArray(hb.biblePlan)) {
      bibleGridEl.innerHTML = hb.biblePlan
        .map((item) => `
          <div class="bible-day-cell ${escapeHtml(item.type || '')}">
            <span class="day">${escapeHtml(item.day)}</span>
            <span class="range">${escapeHtml(item.range)}</span>
          </div>
        `)
        .join('');
    }

    const basisEl = document.getElementById('home-basis-date');
    if (basisEl && hb.basisDate) basisEl.textContent = hb.basisDate;

    const servantsTitleEl = document.getElementById('home-servants-title');
    const servantsBoxEl = document.getElementById('home-servants-box');
    if (servantsTitleEl && hb.servantsTitle) servantsTitleEl.textContent = hb.servantsTitle;
    if (servantsBoxEl && hb.servants) {
      const sv = hb.servants;
      const headHtml = (sv.weeks || []).map((w) => `<th>${escapeHtml(w)}</th>`).join('');
      const rowsHtml = (sv.rows || [])
        .map((r) => `<tr><th>${escapeHtml(r.role)}</th>${(r.names || []).map((n) => `<td>${escapeHtml(n)}</td>`).join('')}</tr>`)
        .join('');
      servantsBoxEl.innerHTML = `
        <div class="servant-table-wrap">
          <table class="servant-table">
            <thead><tr><th>구분</th>${headHtml}</tr></thead>
            <tbody>${rowsHtml}</tbody>
          </table>
        </div>
        <div class="servant-note-row">
          <span><strong>헌금위원</strong>${escapeHtml(sv.offeringOfficer || '')}</span>
          <span><strong>안내위원</strong>${escapeHtml(sv.usher || '')}</span>
          <span><strong>청소</strong>${escapeHtml(sv.cleaning || '')}</span>
        </div>
      `;
    }

    const schedTitleEl = document.getElementById('home-schedule-title');
    const schedBoxEl = document.getElementById('home-schedule-box');
    if (schedTitleEl && hb.scheduleTitle) schedTitleEl.textContent = hb.scheduleTitle;
    if (schedBoxEl && Array.isArray(hb.months)) {
      schedBoxEl.innerHTML = hb.months
        .map((m) => `
          <div class="plan-month-box">
            <h3 class="plan-month-title">${escapeHtml(m.label)}</h3>
            <ul class="plan-list">
              ${(m.items || []).map((it) => `<li><span class="plan-day">${escapeHtml(it.day)}</span><span>${escapeHtml(it.text)}</span></li>`).join('')}
            </ul>
          </div>
        `)
        .join('');
    }
  }

  // 총 방문자 수 카운터 (세션당 1회 집계, 새로고침 중복 방지 · 기존 방문 +200 반영)
  function initVisitorCounter() {
    const pillEl = document.getElementById('visitor-counter');
    const countEl = document.getElementById('total-visits-count');
    if (!pillEl || !countEl) return;

    const BASE_VISIT_OFFSET = 200;
    const alreadyCounted = sessionStorage.getItem('mph_visit_counted') === '1';
    const endpoint = alreadyCounted
      ? 'https://abacus.jasoncameron.dev/get/mokpo-pyunghwa/visits'
      : 'https://abacus.jasoncameron.dev/hit/mokpo-pyunghwa/visits';

    fetch(endpoint)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data && typeof data.value === 'number') {
          const total = BASE_VISIT_OFFSET + data.value;
          countEl.textContent = total.toLocaleString('ko-KR');
          pillEl.hidden = false;
          sessionStorage.setItem('mph_visit_counted', '1');
          localStorage.setItem('mph_last_total_visits', String(total));
        }
      })
      .catch(() => {
        const cached = Number(localStorage.getItem('mph_last_total_visits'));
        if (cached > 0) {
          countEl.textContent = cached.toLocaleString('ko-KR');
          pillEl.hidden = false;
        }
      });
  }

  async function init() {
    initAppSplash();
    initHeaderScroll();
    initMobileMenu();
    initViewRouter();
    initFontSizeToggle();
    initNewsModal();
    initPhotoModal();
    initNewsFilters();
    initGalleryYearFilters();
    initAddressCopy();
    initPwaInstall();
    initVisitorCounter();

    const [newsData, bulletinData, videoData, galleryData, bibleData, siteData, homeBulletinData] = await Promise.all([
      loadJson('data/news.json', FALLBACK_NEWS),
      loadJson('data/bulletin.json', FALLBACK_BULLETINS),
      loadJson('data/videos.json', FALLBACK_VIDEOS),
      loadJson('data/gallery.json', null),
      loadJson('data/bible_mastery.json', null),
      loadJson('data/site.json', null),
      loadJson('data/home_bulletin.json', FALLBACK_HOME_BULLETIN)
    ]);

    allNews = Array.isArray(newsData) ? newsData : FALLBACK_NEWS;
    try { renderSiteConfig(siteData); } catch (e) { console.warn(e); }
    try { renderNews(); } catch (e) { console.warn(e); }
    try { renderBulletins(Array.isArray(bulletinData) ? bulletinData : FALLBACK_BULLETINS); } catch (e) { console.warn(e); }
    try { renderVideos(videoData); } catch (e) { console.warn(e); }
    try { renderGallery(galleryData); } catch (e) { console.warn(e); }
    try { renderBibleMastery(bibleData); } catch (e) { console.warn(e); }
    try { renderHomeBulletinInfo(homeBulletinData || FALLBACK_HOME_BULLETIN); } catch (e) { console.warn(e); }
  }

  document.addEventListener('DOMContentLoaded', init);
})();
