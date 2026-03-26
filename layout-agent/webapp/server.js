/**
 * Vite + Express Backend Server
 * 
 * Vite 웹앱 환경에서 파이썬(Python) 에이전트를 호출하기 위한 로컬 API 서버입니다.
 * package.json에 `npm run server` 스크립트로 동작합니다.
 */

import express from 'express';
import cors from 'cors';
import { exec } from 'child_process';
import path from 'path';
import fs from 'fs';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const PORT = 3001;

app.use(cors());
app.use(express.json());

// 프로젝트 루트 경로 계산
const ROOT_DIR = path.resolve(__dirname, '../../');
const PYTHON_CMD = process.platform === 'win32' ? 'python' : 'python3';

/**
 * 🎨 [API] 디자인 래퍼런스 분석 에이전트 호출
 */
app.post('/api/analyze', (req, res) => {
    const { referenceUrl } = req.body;

    if (!referenceUrl) {
        return res.status(400).json({ error: 'referenceUrl이 필요합니다.' });
    }

    console.log(`[API] 래퍼런스 분석 요청 수신: ${referenceUrl}`);

    // 파이썬 Extractor 스크립트 실행 명령
    const scriptPath = path.join(ROOT_DIR, 'layout-agent', 'analyzer', 'extractor.py');

    // 실제 프로덕션에서는 인자로 URL을 넘겨 파이썬에서 받도록 수정해야 합니다. 
    // (현재는 테스트용 Mock Extractor 실행)
    exec(`${PYTHON_CMD} "${scriptPath}"`, (error, stdout, stderr) => {
        if (error) {
            console.error(`[오류] 파이썬 스크립트 실행 실패: ${error.message}`);
            return res.status(500).json({ error: '분석 중 오류 발생', details: error.message });
        }

        // 분석 후 theme.json 읽기
        const themeJsonPath = path.join(ROOT_DIR, 'layout-agent', 'data', 'theme.json');
        if (fs.existsSync(themeJsonPath)) {
            const themeData = JSON.parse(fs.readFileSync(themeJsonPath, 'utf8'));
            res.json({ success: true, theme: themeData });
        } else {
            res.status(500).json({ error: '테마 파일을 찾을 수 없습니다.' });
        }
    });
});

/**
 * 🤖 [API] 수동 레이아웃 수집 트리거
 */
app.post('/api/collect', (req, res) => {
    console.log(`[API] 수동 수집 요청 수신`);

    const scriptPath = path.join(ROOT_DIR, 'layout-agent', 'run_collector.py');

    // 수집 프로세스를 백그라운드에서 실행 (시간이 오래 걸릴 수 있으므로 일단 즉시 응답)
    exec(`${PYTHON_CMD} "${scriptPath}"`, (error, stdout, stderr) => {
        if (error) {
            console.error(`[오류] 수집 스크립트 실행 실패: ${error.message}`);
            return;
        }
        console.log(`[API] 수집 스크립트 실행 완료`);
    });

    res.json({ success: true, message: '수집 에이전트가 가동되었습니다. 잠시 후 결과가 반영됩니다.' });
});

/**
 * 🖼️ [API] 수집된 레이아웃 리스트 가져오기
 */
app.get('/api/layouts', (req, res) => {
    const layoutsJsonPath = path.join(ROOT_DIR, 'layout-agent', 'data', 'layouts.json');
    if (fs.existsSync(layoutsJsonPath)) {
        const layoutsData = JSON.parse(fs.readFileSync(layoutsJsonPath, 'utf8'));
        res.json(layoutsData);
    } else {
        res.json({ layouts: [], total_count: 0 });
    }
});

/**
 * 🎨 [API] 현재 저장된 테마 가져오기
 */
app.get('/api/theme', (req, res) => {
    const themeJsonPath = path.join(ROOT_DIR, 'layout-agent', 'data', 'theme.json');
    if (fs.existsSync(themeJsonPath)) {
        const themeData = JSON.parse(fs.readFileSync(themeJsonPath, 'utf8'));
        res.json(themeData);
    } else {
        res.json({ error: '저장된 테마가 없습니다.' });
    }
});

app.listen(PORT, () => {
    console.log(`========================================`);
    console.log(`🚀 빙어부장 디자인 에이전트 API 서버 실행 중...`);
    console.log(`➡️  http://localhost:${PORT}`);
    console.log(`========================================`);
});
