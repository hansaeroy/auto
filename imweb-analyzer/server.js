/**
 * 🐟 빙어자동화 - 아임웹 분석기 API 서버
 * Express 서버가 Python analyzer.py를 호출하고 결과를 프론트엔드에 전달합니다.
 */

import express from 'express';
import cors from 'cors';
import path from 'path';
import fs from 'fs';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const PORT = 3002;

app.use(cors());
app.use(express.json());

const DATA_DIR = path.join(__dirname, 'data');
const CACHE_DIR = path.join(DATA_DIR, 'cache');
const AGENT_API_URL = 'http://localhost:8002'; // 마이크로서비스 무전망

// 폴더 생성
[DATA_DIR, CACHE_DIR].forEach(dir => {
    if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true });
    }
});

/**
 * 🔍 [POST /api/analyze] 아임웹 사이트 분석
 */
app.post('/api/analyze', async (req, res) => {
    const { url, force } = req.body;

    if (!url) {
        return res.status(400).json({ error: 'URL이 필요합니다.' });
    }

    // 캐시 파일명 생성 (URL -> Safe Filename)
    const safeUrl = Buffer.from(url).toString('base64').replace(/\//g, '_').substring(0, 200);
    const cachePath = path.join(CACHE_DIR, `${safeUrl}.json`);

    // 1. 캐시 확인 (force 옵션이 없을 때)
    if (!force && fs.existsSync(cachePath)) {
        console.log(`🐟 [캐시 히트] ${url}`);
        try {
            const cachedData = JSON.parse(fs.readFileSync(cachePath, 'utf8'));
            return res.json({ success: true, data: cachedData, cached: true });
        } catch (e) {
            console.error('캐시 읽기 실패, 재분석 진행');
        }
    }

    console.log(`🐟 [새 분석 시작] ${url}`);

    try {
        // FastAPI (agent_api.py) 포트 8002 로 직접 무전 타전!!
        const response = await fetch(`${AGENT_API_URL}/analyzer/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: 'analyze_url', url: url })
        });

        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            throw new Error(`분석관 무전 응답 실패 (${response.status}): ${errData.detail || '알 수 없는 오류'}`);
        }

        const resultData = await response.json();

        // 성공시: 응답으로 받은 분석 결과(resultData.analysis)를 조립공에게 다시 토스!
        console.log(`🔨 [조립 시작] 분석 완료. 코드 조립공에게 무전 타전!`);

        const buildResponse = await fetch(`${AGENT_API_URL}/builder/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: 'generate_code', analysis: resultData.analysis })
        });

        if (!buildResponse.ok) {
            const errData = await buildResponse.json().catch(() => ({}));
            throw new Error(`조립공 무전 응답 실패 (${buildResponse.status}): ${errData.detail || '알 수 없는 오류'}`);
        }

        const buildResult = await buildResponse.json();

        // 최종 조립된 코드까지 하나의 응답 객체로 합쳐서 프론트(main.js)로 리턴
        const finalData = {
            url: url,
            analysis: resultData.analysis,
            guide: resultData.analysis.guide || {}, // 이전 구조 호환용
            generated_code: {
                html: buildResult.html_size,
                css: buildResult.css_size,
                full_page: buildResult.full_page
            }
        };

        // 캐시 파일로 저장
        fs.writeFileSync(cachePath, JSON.stringify(finalData, null, 2));

        res.json({ success: true, data: finalData, cached: false });

    } catch (error) {
        console.error(`[오류] ${error.message}`);
        return res.status(500).json({
            error: '분석/조립 중 오류 발생',
            details: error.message
        });
    }
});

/**
 * 📊 [GET /api/result] 마지막 분석 결과 조회
 */
app.get('/api/result', (req, res) => {
    const resultPath = path.join(DATA_DIR, 'result.json');
    if (fs.existsSync(resultPath)) {
        const data = JSON.parse(fs.readFileSync(resultPath, 'utf8'));
        res.json(data);
    } else {
        res.json({ error: '저장된 분석 결과가 없습니다.' });
    }
});

app.listen(PORT, () => {
    console.log(`========================================`);
    console.log(`🐟 아임웹 분석기 API 서버 실행 중...`);
    console.log(`➡️  http://localhost:${PORT}`);
    console.log(`========================================`);
});
