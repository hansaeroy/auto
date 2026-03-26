// 메인 로직
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    loadLayouts();
    initDragAndDrop();
    initThemeExtractor(); // 테마 로직 초기화
    initCollectorControl(); // 수동 수집 로직 초기화
});

// 1. 네비게이션 탭 스위치
function initNavigation() {
    const navBtns = document.querySelectorAll('.nav-btn');
    const views = document.querySelectorAll('.view');

    navBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            // 버튼 활성화
            navBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            // 뷰 스위치
            const targetId = btn.getAttribute('data-target');
            views.forEach(view => {
                if (view.id === targetId) {
                    view.classList.remove('hidden');
                    view.classList.add('fade-in');
                } else {
                    view.classList.add('hidden');
                    view.classList.remove('fade-in');
                }
            });
        });
    });

    // 칩 필터 로직
    const chips = document.querySelectorAll('.chip');
    chips.forEach(chip => {
        chip.addEventListener('click', () => {
            chips.forEach(c => c.classList.remove('active'));
            chip.classList.add('active');

            // 선택된 카테고리로 필터링 호출
            const category = chip.getAttribute('data-category');
            loadLayouts(category);
        });
    });
}

// 2. 레이아웃 데이터 로드 (실제 데이터와 연동)
async function loadLayouts(filterCategory = 'all') {
    const gallery = document.getElementById('layout-gallery');
    if (!gallery) return;

    try {
        console.log(`[Frontend] 레이아웃 데이터 요청 중... (필터: ${filterCategory})`);
        const response = await fetch('http://localhost:3001/api/layouts');
        const data = await response.json();
        let layouts = data.layouts || [];

        // 카테고리 필터링 적용
        if (filterCategory !== 'all') {
            layouts = layouts.filter(item => item.category === filterCategory);
        }

        if (layouts.length === 0) {
            gallery.innerHTML = `
                <div class="empty-state" style="grid-column: 1 / -1; padding: 4rem;">
                    <span class="emoji">🔍</span>
                    <p>수집된 레이아웃이 없습니다. <br>자동수집 탭에서 수집을 시작해보세요!</p>
                </div>
            `;
            return;
        }

        gallery.innerHTML = ''; // 초기화

        layouts.reverse().forEach(item => { // 최근 것부터 표시
            const card = document.createElement('div');
            card.className = 'layout-card';

            // 썸네일이 없으면 언스플래시 임시 이미지 사용하거나 플레이스홀더
            const thumb = item.thumbnail || `https://images.unsplash.com/photo-1460925895917-afdab827c52f?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80`;

            card.innerHTML = `
                <div class="img-wrapper">
                    <img src="${thumb}" alt="${item.title}" onerror="this.src='https://via.placeholder.com/400x300?text=No+Preview'" loading="lazy">
                    <div class="card-actions">
                        <button class="action-btn" title="NotebookLM 확인" onclick="window.open('${item.url}', '_blank')">🧠</button>
                        <button class="action-btn generate-action" title="코드로 변환하기">✨</button>
                    </div>
                </div>
                <div class="details">
                    <span class="tag">${item.category}</span>
                    <h3>${item.title || '제목 없음'}</h3>
                    <div class="meta">
                        <span>출처: ${item.source}</span>
                        <span>${new Date(item.collected_at).toLocaleDateString()}</span>
                    </div>
                </div>
            `;

            // 변환 버튼 클릭 시 제너레이터 탭으로 이동
            const genBtn = card.querySelector('.generate-action');
            genBtn.addEventListener('click', () => {
                document.querySelector('[data-target="generator"]').click();
                setupGeneratorWithImage(thumb);
            });

            gallery.appendChild(card);
        });
    } catch (error) {
        console.error('레이아웃 로드 실패:', error);
        gallery.innerHTML = '<p style="grid-column: 1 / -1; text-align:center; padding:2rem; color:var(--text-muted)">레이아웃을 불러오지 못했습니다. 서버 상태를 확인하세요.</p>';
    }
}

// 3. 파일 드래그 앤 드롭 및 제너레이터 전환 로직
function initDragAndDrop() {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');

    if (!dropZone || !fileInput) return;

    // 드래그 이벤트 방지
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    // 하이라이트 효과
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.add('dragover'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.remove('dragover'), false);
    });

    // 파일 드롭
    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        handleFiles(files);
    });

    // 파일 선택
    fileInput.addEventListener('change', function () {
        handleFiles(this.files);
    });
}

function handleFiles(files) {
    if (files.length > 0) {
        const file = files[0];
        if (file.type.startsWith('image/')) {
            const reader = new FileReader();
            reader.onload = (e) => setupGeneratorWithImage(e.target.result);
            reader.readAsDataURL(file);
        } else {
            alert('이미지 파일만 업로드 가능합니다!');
        }
    }
}

function setupGeneratorWithImage(imgSrc) {
    const dropZone = document.getElementById('drop-zone');
    const promptSection = document.getElementById('prompt-section');

    // 이미지 프리뷰 렌더링
    dropZone.innerHTML = `
        <div class="preview-container relative w-full h-48 overflow-hidden rounded-lg">
            <img src="${imgSrc}" style="width:100%; height:100%; object-fit:cover; border-radius:8px;" alt="업로드된 스크린샷">
            <button class="secondary-btn" style="position:absolute; top:10px; right:10px; background:rgba(0,0,0,0.6); padding:0.5rem;" onclick="location.reload()">다른 파일 선택</button>
        </div>
    `;
    dropZone.classList.remove('p-8');
    dropZone.style.border = 'none';
    dropZone.style.background = 'transparent';

    // 프롬프트 섹션 표시
    promptSection.classList.remove('hidden');

    // 버튼 이벤트
    const generateBtn = document.querySelector('.generate-btn');
    generateBtn.onclick = simulateGeneration;
}

function simulateGeneration() {
    const placeholder = document.querySelector('.code-editor-placeholder');

    // 로딩 상태 표시
    placeholder.innerHTML = `
        <div class="empty-state">
            <span class="emoji pulse" style="font-size:3rem">🚀</span>
            <p>Antigravity 에이전트가 코드를 짜고 있습니다...<br><span style="color:var(--text-muted); font-size:0.9rem">(HTML/CSS 작성 및 톤앤매너 적용 중)</span></p>
        </div>
    `;

    // 2.5초 후 결과 표시
    setTimeout(() => {
        placeholder.innerHTML = `
            <pre style="width:100%; height:100%; margin:0; padding:1.5rem; color:#e2e8f0; font-family:'Courier New', monospace; font-size:0.9rem; overflow:auto; text-align:left;">
<span style="color:#f43f5e">&lt;!-- 생성된 히어로 섹션 --&gt;</span>
<span style="color:#38bdf8">&lt;section</span> <span style="color:#a3e635">class</span>="<span style="color:#fbbf24">hero-container glass-panel</span>"<span style="color:#38bdf8">&gt;</span>
  <span style="color:#38bdf8">&lt;div</span> <span style="color:#a3e635">class</span>="<span style="color:#fbbf24">content</span>"<span style="color:#38bdf8">&gt;</span>
    <span style="color:#38bdf8">&lt;h1</span> <span style="color:#a3e635">class</span>="<span style="color:#fbbf24">text-gradient</span>"<span style="color:#38bdf8">&gt;</span>차세대 AI 솔루션<span style="color:#38bdf8">&lt;/h1&gt;</span>
    <span style="color:#38bdf8">&lt;p&gt;</span>당신의 비즈니스를 새로운 차원으로 끌어올리세요.<span style="color:#38bdf8">&lt;/p&gt;</span>
    <span style="color:#38bdf8">&lt;button</span> <span style="color:#a3e635">class</span>="<span style="color:#fbbf24">primary-btn</span>"<span style="color:#38bdf8">&gt;</span>무료로 시작하기<span style="color:#38bdf8">&lt;/button&gt;</span>
  <span style="color:#38bdf8">&lt;/div&gt;</span>
  <span style="color:#38bdf8">&lt;div</span> <span style="color:#a3e635">class</span>="<span style="color:#fbbf24">visual</span>"<span style="color:#38bdf8">&gt;</span>
    <span style="color:#f43f5e">&lt;!-- 3D 오브젝트 또는 대시보드 스크린샷 렌더링 영역 --&gt;</span>
  <span style="color:#38bdf8">&lt;/div&gt;</span>
<span style="color:#38bdf8">&lt;/section&gt;</span>

<span style="color:#f43f5e">/* CSS (선택된 테마 적용됨) */</span>
<span style="color:#fbbf24">.hero-container</span> {
  <span style="color:#38bdf8">display</span>: flex;
  <span style="color:#38bdf8">align-items</span>: center;
  <span style="color:#38bdf8">padding</span>: 4rem 2rem;
  <span style="color:#38bdf8">background</span>: var(--glass-bg);
  <span style="color:#38bdf8">backdrop-filter</span>: var(--glass-blur);
  <span style="color:#38bdf8">border-radius</span>: 24px;
}
            </pre>
        `;
    }, 2500);
}

// 4. 테마(톤앤매너) 추출 로직
function initThemeExtractor() {
    const extractBtn = document.getElementById('extract-btn');
    const urlInput = document.getElementById('ref-url-input');
    const statusDiv = document.getElementById('extracting-status');
    const resultArea = document.getElementById('theme-result-area');
    const emptyState = document.getElementById('theme-empty-state');

    if (!extractBtn) return;

    // 페이지 로드 시 기존 테마 가져오기
    fetchTheme();

    extractBtn.addEventListener('click', async () => {
        const url = urlInput.value.trim();
        if (!url) {
            alert('분석할 웹사이트 URL을 입력해주세요!');
            return;
        }

        // 로딩 상태 표시
        extractBtn.disabled = true;
        statusDiv.classList.remove('hidden');
        resultArea.classList.add('hidden');
        emptyState.classList.add('hidden');

        try {
            const response = await fetch('http://localhost:3001/api/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ referenceUrl: url })
            });

            const data = await response.json();

            if (data.success && data.theme) {
                renderTheme(data.theme);
            } else {
                alert('테마 추출 실패: ' + (data.error || '알 수 없는 오류'));
                emptyState.classList.remove('hidden');
            }
        } catch (error) {
            console.error('API 에러:', error);
            alert('서버 통신 중 오류가 발생했습니다. (백엔드 서버가 실행 중인지 확인하세요)');
            emptyState.classList.remove('hidden');
        } finally {
            extractBtn.disabled = false;
            statusDiv.classList.add('hidden');
        }
    });
}

// 기존 저장된 테마 가져오기
async function fetchTheme() {
    try {
        const response = await fetch('http://localhost:3001/api/theme');
        const data = await response.json();

        if (!data.error && data.theme_info) {
            renderTheme(data);
        }
    } catch (error) {
        console.log('초기 테마 로드 실패 (서버가 아직 준비되지 않았거나 저장된 테마가 없음)');
    }
}

// 추출된 테마 정보를 화면에 렌더링
function renderTheme(themeData) {
    const emptyState = document.getElementById('theme-empty-state');
    const resultArea = document.getElementById('theme-result-area');

    emptyState.classList.add('hidden');
    resultArea.classList.remove('hidden');

    const info = themeData.theme_info;
    const tokens = themeData.tokens;

    // 테마 기본 정보
    document.getElementById('theme-name').textContent = info.name || '추출된 테마';
    document.getElementById('theme-desc').textContent = `${info.source || '로컬'} 에서 추출됨 (${info.description})`;

    // 컬러 팔레트 렌더링
    const colorsDiv = document.getElementById('theme-colors');
    colorsDiv.innerHTML = '';

    if (tokens.colors) {
        Object.entries(tokens.colors).forEach(([key, value]) => {
            const swatch = document.createElement('div');
            swatch.className = 'color-swatch-wrapper';
            swatch.style.display = 'inline-block';
            swatch.style.marginRight = '1rem';
            swatch.style.textAlign = 'center';

            swatch.innerHTML = `
                <div class="color-swatch" style="background:${value}; width:40px; height:40px; border-radius:50%; margin:0 auto; box-shadow:0 4px 10px rgba(0,0,0,0.5); border:2px solid rgba(255,255,255,0.2)"></div>
                <div style="font-size:0.75rem; color:var(--text-muted); margin-top:0.5rem">${key}</div>
            `;
            colorsDiv.appendChild(swatch);
        });
    }

    // 타이포그래피 렌더링
    const typoDiv = document.getElementById('theme-typo');
    typoDiv.innerHTML = '';
    if (tokens.typography) {
        Object.entries(tokens.typography).forEach(([key, value]) => {
            typoDiv.innerHTML += `<div style="margin-bottom:0.2rem"><span style="color:var(--text-muted)">${key}:</span> ${value}</div>`;
        });
    }

    // 효과 렌더링
    const effectsDiv = document.getElementById('theme-effects');
    effectsDiv.innerHTML = '';
    if (tokens.effects) {
        Object.entries(tokens.effects).forEach(([key, value]) => {
            effectsDiv.innerHTML += `<div style="margin-bottom:0.2rem"><span style="color:var(--text-muted)">${key}:</span> ${value}</div>`;
        });
    }
}

// 5. 에이전트 제어 및 수동 수집 로직
function initCollectorControl() {
    const collectBtn = document.getElementById('collect-btn');
    const consoleBox = document.getElementById('agent-console');

    if (!collectBtn) return;

    collectBtn.addEventListener('click', async () => {
        if (!confirm('수동 수집을 시작하시겠습니까? (약 1~2분 소요될 수 있습니다)')) return;

        collectBtn.disabled = true;
        logToConsole('🚀 수동 수집 에이전트 가동 요청 중...');

        try {
            const response = await fetch('http://localhost:3001/api/collect', { method: 'POST' });
            const data = await response.json();

            if (data.success) {
                logToConsole('📡 [INFO] 에이전트가 백그라운드에서 실행되었습니다.');
                logToConsole('📡 [INFO] 수집이 끝나면 자동으로 라이브러리에 반영됩니다.');

                // 5초마다 레이아웃 목록 갱신 시도
                let attempts = 0;
                const interval = setInterval(async () => {
                    attempts++;
                    await loadLayouts();
                    if (attempts > 12) clearInterval(interval); // 1분간만 체크
                }, 5000);

            } else {
                logToConsole('❌ [ERROR] 에이전트 가동 실패: ' + data.error);
            }
        } catch (error) {
            logToConsole('❌ [ERROR] 서버 통신 중 오류 발생');
        } finally {
            // 버튼은 30초 후에나 다시 활성화 (중복 실행 방지)
            setTimeout(() => {
                collectBtn.disabled = false;
            }, 30000);
        }
    });

    function logToConsole(msg) {
        const time = new Date().toLocaleTimeString();
        const p = document.createElement('p');
        p.textContent = `[${time}] ${msg}`;
        p.classList.add('fade-in');
        consoleBox.prepend(p); // 최신 로그가 위로
    }
}
