/**
 * 🐟 아임웹 분석기 — 프론트엔드 로직
 */

// ============================================================
// 전역 상태
// ============================================================
let analysisData = null;

// ============================================================
// 분석 시작
// ============================================================
async function startAnalysis() {
    const input = document.getElementById('url-input');
    const errorEl = document.getElementById('input-error');
    const url = input.value.trim();

    // 유효성 검사
    if (!url) {
        showError('URL을 입력해주세요.');
        return;
    }

    if (!url.startsWith('http')) {
        showError('올바른 URL을 입력해주세요. (https:// 포함)');
        return;
    }

    hideError();
    showLoading();

    try {
        // 로딩 스텝 애니메이션
        animateSteps();

        const res = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url })
        });

        const result = await res.json();

        if (!res.ok || !result.success) {
            throw new Error(result.error || '분석에 실패했습니다.');
        }

        analysisData = result.data;
        showResults(analysisData);
    } catch (err) {
        hideLoading();
        showInputSection();
        showError(`분석 실패: ${err.message}`);
    }
}

// ============================================================
// UI 전환
// ============================================================
function showInputSection() {
    document.getElementById('input-section').style.display = '';
    document.getElementById('loading-section').style.display = 'none';
    document.getElementById('result-section').style.display = 'none';
}

function showLoading() {
    document.getElementById('input-section').style.display = 'none';
    document.getElementById('loading-section').style.display = '';
    document.getElementById('result-section').style.display = 'none';
    // 스텝 리셋
    document.querySelectorAll('.loading-steps .step').forEach(s => {
        s.classList.remove('active', 'done');
    });
    document.getElementById('step-load').classList.add('active');
}

function hideLoading() {
    document.getElementById('loading-section').style.display = 'none';
}

function showResults(data) {
    hideLoading();
    document.getElementById('input-section').style.display = 'none';
    document.getElementById('result-section').style.display = '';

    renderSummary(data.analysis.summary);
    renderTree(data.analysis.sections);
    renderGuide(data.guide);
    renderFullCode(data.generated_code);
    renderTypeChart(data.analysis.summary.widget_types);
}

function resetView() {
    analysisData = null;
    document.getElementById('url-input').value = '';
    showInputSection();
}

function showError(msg) {
    const el = document.getElementById('input-error');
    el.textContent = msg;
    el.style.display = '';
}

function hideError() {
    document.getElementById('input-error').style.display = 'none';
}

// ============================================================
// 로딩 스텝 애니메이션
// ============================================================
function animateSteps() {
    setTimeout(() => {
        document.getElementById('step-load').classList.remove('active');
        document.getElementById('step-load').classList.add('done');
        document.getElementById('step-load').textContent = '✅ 페이지 로딩';
        document.getElementById('step-scan').classList.add('active');
    }, 4000);

    setTimeout(() => {
        document.getElementById('step-scan').classList.remove('active');
        document.getElementById('step-scan').classList.add('done');
        document.getElementById('step-scan').textContent = '✅ 위젯 스캔';
        document.getElementById('step-guide').classList.add('active');
    }, 8000);
}

// ============================================================
// 요약 카드 렌더
// ============================================================
function renderSummary(summary) {
    animateCount('val-sections', summary.total_sections);
    animateCount('val-widgets', summary.total_widgets);
    animateCount('val-code', summary.code_widgets);
    animateCount('val-text', summary.text_widgets);
    const otherCount = summary.image_widgets + summary.button_widgets + summary.other_widgets;
    animateCount('val-other', otherCount);
}

function animateCount(id, target) {
    const el = document.getElementById(id);
    let current = 0;
    const duration = 600;
    const start = performance.now();

    function tick(now) {
        const progress = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        current = Math.round(eased * target);
        el.textContent = current;
        if (progress < 1) requestAnimationFrame(tick);
    }

    requestAnimationFrame(tick);
}

// ============================================================
// 탭 전환
// ============================================================
function switchTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tabName);
    });
    document.querySelectorAll('.tab-content').forEach(tc => {
        tc.classList.toggle('active', tc.id === `tab-${tabName}`);
    });
}

// ============================================================
// 트리 뷰 렌더
// ============================================================
function renderTree(sections) {
    const container = document.getElementById('tree-container');
    container.innerHTML = '';

    sections.forEach((section, idx) => {
        const sectionEl = document.createElement('div');
        sectionEl.className = 'tree-section';

        // 헤더
        const header = document.createElement('div');
        header.className = 'tree-section-header open';
        header.innerHTML = `
            <span class="section-toggle">▶</span>
            <span class="section-title">📦 섹션 #${idx + 1}</span>
            <span class="section-meta">${section.widgets.length}개 위젯 · ID: ${section.id}</span>
        `;
        header.onclick = () => {
            header.classList.toggle('open');
            const widgets = sectionEl.querySelector('.tree-widgets');
            if (widgets) widgets.style.display = header.classList.contains('open') ? '' : 'none';
        };

        sectionEl.appendChild(header);

        // 섹션 스타일 정보
        if (section.style) {
            const styleInfo = document.createElement('div');
            styleInfo.className = 'section-style-info';
            const parts = [];
            if (section.style.backgroundColor && section.style.backgroundColor !== 'rgba(0, 0, 0, 0)') {
                parts.push(`bg: ${section.style.backgroundColor}`);
            }
            if (section.style.backgroundImage && section.style.backgroundImage !== 'none') {
                parts.push(`bg-img: ${section.style.backgroundImage.substring(0, 60)}...`);
            }
            if (parts.length > 0) {
                styleInfo.textContent = parts.join(' | ');
                sectionEl.appendChild(styleInfo);
            }
        }

        // 위젯 목록
        const widgetsEl = document.createElement('div');
        widgetsEl.className = 'tree-widgets';

        section.widgets.forEach(widget => {
            const wEl = document.createElement('div');
            wEl.className = 'tree-widget';

            const badgeClass = getBadgeClass(widget.type);
            const emoji = getWidgetEmoji(widget.type);

            let previewHTML = '';

            if (widget.type === 'code') {
                previewHTML = `
                    <div class="widget-preview">코드 위젯 — 사용자 커스텀 코드</div>
                    <div class="code-block-header">
                        <span class="code-block-label">HTML 소스</span>
                        <button class="copy-btn" onclick="copyCode(this)">📋 복사</button>
                    </div>
                    <div class="code-block">${escapeHtml(widget.code_content || '').substring(0, 1000)}</div>
                `;
            } else if (widget.type === 'text') {
                const styleList = (widget.inline_styles || []).map(s =>
                    `<div class="inline-style-item">
                        <span class="inline-style-tag">&lt;${s.tag}&gt;</span>
                        <span class="inline-style-value">${escapeHtml(s.style || '')}</span>
                    </div>`
                ).join('');

                previewHTML = `
                    <div class="widget-preview">${escapeHtml((widget.text_content || '').substring(0, 100))}</div>
                `;

                if (widget.html_content) {
                    previewHTML += `
                        <div class="code-block-header">
                            <span class="code-block-label">인라인 스타일 HTML</span>
                            <button class="copy-btn" onclick="copyCode(this)">📋 복사</button>
                        </div>
                        <div class="code-block">${escapeHtml(widget.html_content).substring(0, 800)}</div>
                    `;
                }

                if (styleList) {
                    previewHTML += `
                        <div class="code-block-header">
                            <span class="code-block-label">인라인 스타일 목록</span>
                        </div>
                        <div class="inline-style-list">${styleList}</div>
                    `;
                }
            } else if (widget.type === 'image') {
                const imgUrl = widget.image_url || '';
                previewHTML = `
                    <div class="widget-preview">
                        ${imgUrl ? `<div style="font-size:0.78rem;color:var(--text-muted);word-break:break-all;">🖼️ ${imgUrl.substring(0, 80)}...</div>` : '이미지 위젯'}
                    </div>
                `;
            } else if (widget.type === 'button') {
                previewHTML = `
                    <div class="widget-preview">
                        🔘 "${escapeHtml(widget.button_text || '')}" → ${escapeHtml(widget.button_link || 'N/A')}
                    </div>
                `;
            } else {
                previewHTML = `
                    <div class="widget-preview">${escapeHtml((widget.inner_text || '').substring(0, 100)) || widget.type + ' 위젯'}</div>
                `;
            }

            wEl.innerHTML = `
                <span class="widget-badge ${badgeClass}">${emoji} ${widget.type}</span>
                <div class="widget-detail">
                    <div class="widget-id">${widget.id}</div>
                    ${previewHTML}
                </div>
            `;

            widgetsEl.appendChild(wEl);
        });

        sectionEl.appendChild(widgetsEl);
        container.appendChild(sectionEl);
    });
}

// ============================================================
// 가이드 뷰 렌더
// ============================================================
function renderGuide(guide) {
    const container = document.getElementById('guide-container');
    container.innerHTML = '';

    if (!guide || !guide.steps) return;

    guide.steps.forEach((step, idx) => {
        const sectionEl = document.createElement('div');
        sectionEl.className = 'guide-section';

        let styleHTML = '';
        if (step.style_settings && Object.keys(step.style_settings).length > 0) {
            styleHTML = Object.entries(step.style_settings)
                .map(([k, v]) => `${k}: ${v}`)
                .join(' · ');
        }

        sectionEl.innerHTML = `
            <div class="guide-section-title">📦 ${step.title} — ${step.instruction}</div>
            ${styleHTML ? `<div class="guide-section-style">${styleHTML}</div>` : ''}
        `;

        (step.widget_steps || []).forEach((ws, wIdx) => {
            const stepEl = document.createElement('div');
            stepEl.className = `guide-step step-${ws.widget_type}`;

            let content = `
                <div class="guide-step-title">${wIdx + 1}. ${ws.guide}</div>
                <div class="guide-step-detail">${ws.detail || ''}</div>
            `;

            if (ws.action === 'CODE_PASTE' && ws.code) {
                content += `
                    <div class="code-block-header">
                        <span class="code-block-label">붙여넣을 코드</span>
                        <button class="copy-btn" onclick="copyCode(this)">📋 복사</button>
                    </div>
                    <div class="code-block">${escapeHtml(ws.code).substring(0, 1500)}</div>
                `;
            }

            if (ws.action === 'INLINE_STYLE' && ws.html_content) {
                content += `
                    <div class="code-block-header">
                        <span class="code-block-label">인라인 스타일 HTML 코드</span>
                        <button class="copy-btn" onclick="copyCode(this)">📋 복사</button>
                    </div>
                    <div class="code-block">${escapeHtml(ws.html_content).substring(0, 1000)}</div>
                `;

                if (ws.computed_style) {
                    const cs = ws.computed_style;
                    const styleStr = Object.entries(cs)
                        .filter(([_, v]) => v)
                        .map(([k, v]) => `${k}: ${v}`)
                        .join('; ');
                    if (styleStr) {
                        content += `
                            <div class="code-block-header">
                                <span class="code-block-label">Computed 스타일</span>
                            </div>
                            <div class="code-block">${escapeHtml(styleStr)}</div>
                        `;
                    }
                }
            }

            if (ws.action === 'BUTTON_SETUP' && ws.button_style) {
                const bs = ws.button_style;
                const styleStr = Object.entries(bs)
                    .filter(([_, v]) => v)
                    .map(([k, v]) => `${k}: ${v}`)
                    .join('; ');
                if (styleStr) {
                    content += `
                        <div class="code-block-header">
                            <span class="code-block-label">버튼 스타일</span>
                        </div>
                        <div class="code-block">${escapeHtml(styleStr)}</div>
                    `;
                }
            }

            stepEl.innerHTML = content;
            sectionEl.appendChild(stepEl);
        });

        container.appendChild(sectionEl);
    });
}

// ============================================================
// 위젯 타입 분포 차트
// ============================================================
function renderTypeChart(widgetTypes) {
    const container = document.getElementById('types-container');
    container.innerHTML = '';

    if (!widgetTypes || Object.keys(widgetTypes).length === 0) {
        container.innerHTML = '<div style="text-align:center;color:var(--text-muted);padding:40px;">위젯 데이터가 없습니다.</div>';
        return;
    }

    const sorted = Object.entries(widgetTypes).sort((a, b) => b[1] - a[1]);
    const maxVal = sorted[0][1];

    const chart = document.createElement('div');
    chart.className = 'type-bar-chart';

    const colors = {
        code: 'var(--accent-red)',
        text: 'var(--accent-yellow)',
        image: 'var(--accent-green)',
        button: 'var(--accent-purple)',
        padding: 'var(--accent-cyan)',
        hr: 'var(--text-muted)',
        video: 'var(--accent-pink)',
        shop_showcase: 'var(--accent-blue)',
    };

    sorted.forEach(([type, count]) => {
        const pct = Math.max((count / maxVal) * 100, 8);
        const color = colors[type] || 'var(--accent-blue)';
        const emoji = getWidgetEmoji(type);

        const row = document.createElement('div');
        row.className = 'type-row';
        row.innerHTML = `
            <div class="type-label">${emoji} ${type}</div>
            <div class="type-bar-wrap">
                <div class="type-bar" style="width:0%;background:${color};">${count}개</div>
            </div>
        `;
        chart.appendChild(row);

        // 애니메이션
        requestAnimationFrame(() => {
            setTimeout(() => {
                row.querySelector('.type-bar').style.width = `${pct}%`;
            }, 100);
        });
    });

    container.appendChild(chart);
}

// ============================================================
// 풀코드 뷰 렌더 & 액션
// ============================================================
// 풀코드 뷰 렌더 & 액션 (v2: 섹션별 CodePen 스타일)
// ============================================================
function renderFullCode(data) {
    if (!data || !data.generated_code) return;
    const gc = data.generated_code;
    const container = document.getElementById('fullcode-sections');
    const cacheInfo = document.getElementById('cache-info');

    // 캐시 정보 표시
    if (data.cached) {
        cacheInfo.innerHTML = '<span class="cached-badge">⚡ 캐시 데이터 사용됨</span>';
    } else {
        cacheInfo.innerHTML = '';
    }

    container.innerHTML = '';

    if (!gc.sections_code || gc.sections_code.length === 0) {
        container.innerHTML = '<div class="loading-placeholder">코드 데이터가 없습니다.</div>';
        return;
    }

    gc.sections_code.forEach((sec, idx) => {
        const card = document.createElement('div');
        card.className = 'section-card';
        card.dataset.index = idx;

        card.innerHTML = `
            <div class="section-card-header">
                <div class="section-card-title">
                    📦 섹션 #${idx + 1} <small style="opacity:0.6; font-size:0.8rem; margin-left:10px;">ID: ${sec.id}</small>
                </div>
                <div class="section-card-actions">
                    <button class="btn-icon" onclick="copySectionCode(${idx})" title="현재 탭 코드 복사">📋</button>
                </div>
            </div>
            <div class="section-card-body">
                <!-- 왼쪽: 코드 영역 -->
                <div class="code-side">
                    <div class="code-tabs">
                        <button class="code-tab-btn active" onclick="switchSectionTab(${idx}, 'html')">HTML</button>
                        <button class="code-tab-btn" onclick="switchSectionTab(${idx}, 'css')">CSS</button>
                        ${sec.js ? `<button class="code-tab-btn" onclick="switchSectionTab(${idx}, 'js')">JS</button>` : ''}
                    </div>
                    <div class="code-content-wrapper">
                        <pre id="code-html-${idx}" class="section-code language-html">${escapeHtml(sec.html)}</pre>
                        <pre id="code-css-${idx}" class="section-code language-css" style="display:none;">${escapeHtml(sec.css)}</pre>
                        <pre id="code-js-${idx}" class="section-code language-javascript" style="display:none;">${escapeHtml(sec.js)}</pre>
                    </div>
                </div>
                <!-- 오른쪽: 미리보기 영역 -->
                <div class="preview-side">
                    <div class="preview-header">
                        <span class="preview-dot" style="background:#ff5f56"></span>
                        <span class="preview-dot" style="background:#ffbd2e"></span>
                        <span class="preview-dot" style="background:#27c93f"></span>
                        <span style="margin-left:5px">Live Preview</span>
                    </div>
                    <iframe id="preview-iframe-${idx}" class="preview-iframe" title="Section Preview"></iframe>
                </div>
            </div>
        `;

        container.appendChild(card);

        // iframe에 HTML 주입
        const iframe = document.getElementById(`preview-iframe-${idx}`);
        const doc = iframe.contentWindow.document;
        doc.open();
        doc.write(sec.preview_html);
        doc.close();
    });
}

function switchSectionTab(idx, type) {
    const card = document.querySelector(`.section-card[data-index="${idx}"]`);
    if (!card) return;

    // 버튼 활성화
    const buttons = card.querySelectorAll('.code-tab-btn');
    buttons.forEach(btn => {
        btn.classList.toggle('active', btn.textContent.toLowerCase() === type);
    });

    // 코드 블록 표시
    const blocks = card.querySelectorAll('.section-code');
    blocks.forEach(block => {
        block.style.display = block.id === `code-${type}-${idx}` ? 'block' : 'none';
    });
}

function copySectionCode(idx) {
    const card = document.querySelector(`.section-card[data-index="${idx}"]`);
    if (!card) return;

    const visibleCode = Array.from(card.querySelectorAll('.section-code')).find(el => el.style.display !== 'none');
    if (!visibleCode) return;

    navigator.clipboard.writeText(visibleCode.textContent).then(() => {
        const btn = card.querySelector('.btn-icon[onclick^="copySectionCode"]');
        const orig = btn.innerHTML;
        btn.innerHTML = '✅';
        setTimeout(() => { btn.innerHTML = orig; }, 1500);
    });
}

function downloadFullCode() {
    if (!analysisData || !analysisData.generated_code) return;

    const fullPage = analysisData.generated_code.full_page;
    const blob = new Blob([fullPage], { type: 'text/html;charset=utf-8' });
    const url = URL.createObjectURL(blob);

    const a = document.createElement('a');
    a.href = url;
    a.download = 'imweb-clone.html';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

function copyFullCode() {
    if (!analysisData || !analysisData.generated_code) return;
    const activeCode = document.querySelector('.fc-content.active code').textContent;

    navigator.clipboard.writeText(activeCode).then(() => {
        const btn = document.querySelector('.action-btn[onclick="copyFullCode()"]');
        const orig = btn.textContent;
        btn.textContent = '✅ 복사됨!';
        setTimeout(() => { btn.textContent = orig; }, 1500);
    });
}

function previewFullCode() {
    if (!analysisData || !analysisData.generated_code) return;

    // 새 창에 풀코드 렌더링
    const w = window.open('', '_blank');
    w.document.open();
    w.document.write(analysisData.generated_code.full_page);
    w.document.close();
}

// ============================================================
// 유틸리티
// ============================================================
function escapeHtml(str) {
    if (!str) return '';
    return str
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

function getBadgeClass(type) {
    const map = {
        code: 'badge-code',
        text: 'badge-text',
        image: 'badge-image',
        button: 'badge-button'
    };
    return map[type] || 'badge-default';
}

function getWidgetEmoji(type) {
    const map = {
        code: '💻',
        text: '📝',
        image: '🖼️',
        button: '🔘',
        padding: '↕️',
        hr: '➖',
        video: '🎬',
        map: '🗺️',
        form: '📋',
        shop_showcase: '🛒',
        gallery: '🎨',
        slide: '🎠',
        menu_list: '📑'
    };
    return map[type] || '⚙️';
}

function copyCode(btn) {
    const codeBlock = btn.closest('.widget-detail, .guide-step').querySelector('.code-block');
    if (!codeBlock) return;

    const text = codeBlock.textContent;
    navigator.clipboard.writeText(text).then(() => {
        const orig = btn.textContent;
        btn.textContent = '✅ 복사됨!';
        setTimeout(() => { btn.textContent = orig; }, 1500);
    });
}

// 엔터키 지원
document.addEventListener('DOMContentLoaded', () => {
    const input = document.getElementById('url-input');
    if (input) {
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') startAnalysis();
        });
    }
});
