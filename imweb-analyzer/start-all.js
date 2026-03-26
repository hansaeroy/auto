const { spawn } = require('child_process');
const path = require('path');

/**
 * 🐟 아임웹 분석기 통합 실행 엔진
 * -----------------------------------------
 * 1. Python API (Engine)
 * 2. Express Server (Backend)
 * 3. Vite UI (Frontend)
 */

const colors = {
    reset: "\x1b[0m",
    python: "\x1b[36m", // Cyan
    express: "\x1b[32m", // Green
    vite: "\x1b[33m",   // Yellow
    error: "\x1b[31m"    // Red
};

function runProcess(name, command, args, color) {
    const process = spawn(command, args, { 
        shell: true,
        stdio: ['inherit', 'pipe', 'pipe']
    });

    process.stdout.on('data', (data) => {
        const lines = data.toString().split('\n');
        lines.forEach(line => {
            if (line.trim()) console.log(`${color}[${name}]${colors.reset} ${line}`);
        });
    });

    process.stderr.on('data', (data) => {
        const lines = data.toString().split('\n');
        lines.forEach(line => {
            if (line.trim()) console.error(`${colors.error}[${name}-ERR]${colors.reset} ${line}`);
        });
    });

    return process;
}

console.log(`${colors.python}🚀 아임웹 분석기 통합 가동을 시작합니다! (빙어부장 모드)${colors.reset}\n`);

// 1. Python API 실행
const pythonProcess = runProcess('ENGINE', 'python', ['-m', 'uvicorn', 'agent_api:app', '--port', '8002'], colors.python);

// 2. Express Server 실행
const expressProcess = runProcess('SERVER', 'node', ['server.js'], colors.express);

// 3. Vite UI 실행
const viteProcess = runProcess('UI', 'npx', ['vite', '--host'], colors.vite);

// 프로세스 종료 처리
process.on('SIGINT', () => {
    console.log(`\n${colors.error}🛑 시스템을 종료합니다...${colors.reset}`);
    pythonProcess.kill();
    expressProcess.kill();
    viteProcess.kill();
    process.exit();
});
