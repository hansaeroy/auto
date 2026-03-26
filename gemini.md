# 📜 gemini.md: 프로젝트 법전 (The Law)

> **"이곳은 시스템의 뼈대가 되는 데이터 스키마와 불변의 규칙을 기록하는 성소입니다."** 🫡🐟

## 1. 데이터 우선 원칙 (Data-First Rule)
- 어떤 도구(Tool)를 구축하기 전, 반드시 이 파일 하단에 **JSON Data Schema**(Payload 형태)를 정의해야 합니다.
- 입출력 형태가 확정되지 않은 코딩은 금지됩니다. (대표님 컨펌 필수)

## 2. 시스템 가이드라인 참조
- 페르소나 및 아키텍처 등 운영에 관한 상세 지침은 [CLAUDE.md](file:///c:/Users/medim/OneDrive/문서/code/자동화연구원/CLAUDE.md)를 따릅니다.

---

## 🏛️ 데이터 스키마 (Data Schemas)

## 🏛️ 데이터 스키마 및 프로젝트 헌법 (Space for Data)
*(여기에 현재 프로젝트의 데이터 구조와 비즈니스 규칙을 기록하십시오)*

### [음성 입력 자동 (Voice Automator)]
- **입력 스키마**: 
  ```json
  {
    "audio": "System Microphone Stream",
    "triggers": {
      "wake": "빙어야 (또는 '빙어')",
      "stop": "처리해",
      "exit": "퇴근"
    }
  }
  ```
- **출력 스키마**:
  ```json
  {
    "system_action": "Windows Hotkey (Win+H) / Enter / Exit",
    "tray_status": "Icon Title Update",
    "log": "bing_eo_log.txt"
  }
  ```
- **특이사항**: Google Speech Recognition API 사용 (인터넷 연결 필수), pystray 활용 트레이 상주.
