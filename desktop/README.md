# 스쿼드 해체 분석기 (Squad Analyzer)

리그 오브 레전드 클랜 내전(custom game) 도구입니다. LoL 클라이언트(LCU)를 읽어
팀 밸런스를 분석하고, 경기 기록을 구글 시트에 저장하며, Discord 웹훅으로 결과를
공지합니다. Windows(PyInstaller onedir)와 macOS(`.app` 번들, Apple Silicon arm64 · Intel x86_64)로
빌드됩니다.

## 다운로드 / 설치

최신 서명된 빌드:
[releases/latest](https://github.com/kjp1583-art/squad-analyzer/releases/latest) →
`squad_analyzer.zip` 다운로드 → 압축 해제 → `squad_analyzer.exe` 실행.

배포본은 SignPath Foundation(무료 OSS 코드서명)으로 Authenticode 서명되어 있어
SmartScreen/Defender 차단이 줄어듭니다. 앱은 실행 시 최신 릴리스로 자동 업데이트됩니다.

## macOS (Apple Silicon · Intel)

macOS 는 `SquadAnalyzer.app` 번들로 빌드합니다. 아키텍처별로 따로 빌드하며 GitHub Actions
`Analyzer macOS build` 워크플로를 실행하면 아티팩트로 받을 수 있습니다.

### 내 맥 아키텍처 확인
화면 왼쪽 위 Apple 메뉴 → **이 Mac에 관하여**:

| 표시 | 아키텍처 | 받을 파일 |
|---|---|---|
| 칩 `Apple M1/M2/M3/M4…` | arm64 | `SquadAnalyzer-macOS-arm64.zip` |
| 프로세서 `Intel` | x86_64 | `SquadAnalyzer-macOS-x86_64.zip` |

### 설치
1. 받은 zip 을 압축 해제하고 `SquadAnalyzer.app` 을 `/Applications` 로 옮깁니다.
2. **첫 실행(게이트키퍼 우회)** — 받은 zip 에는 격리(quarantine) 플래그가 붙어 첫 실행이 막힙니다.
   - **macOS 15(Sequoia) 이상**: `SquadAnalyzer.app` 을 두 번 클릭해 "확인되지 않은 개발자…" 경고가 뜨면
     **완료**로 닫습니다 → **시스템 설정 → 개인정보 보호 및 보안 → 아래쪽 '보안' 영역**에서 방금 차단된
     앱 옆의 **열기(그래도 열기)** 를 누르고 → 로그인 암호를 넣은 뒤 다시 열기를 누릅니다.
     (이 버튼은 앱을 열려고 한 뒤 약 1시간 동안 보입니다. 한 번 허용하면 이후엔 두 번 클릭으로 열립니다.)
   - **macOS 14(Sonoma) 이하**: `SquadAnalyzer.app` 을 **우클릭(Control+클릭) → 열기 → 열기**.
   - 또는 터미널에서 격리 플래그를 지워도 됩니다:

     ```bash
     xattr -dr com.apple.quarantine "/Applications/SquadAnalyzer.app"
     ```

배포본은 Apple Developer ID 서명·공증(notarization) 없이 **ad-hoc 서명**만 되어 있습니다. Apple Silicon 은
서명 없는 바이너리를 실행하지 않으므로 서명은 되어 있지만, 다운로드한 zip 에 붙는 격리 플래그 때문에
첫 실행 안내가 나옵니다. 위 2번처럼 한 번만 열어 주면 이후에는 더블클릭으로 실행됩니다.

### 로그 · 설정 · 캐시 위치

| 용도 | 경로 |
|---|---|
| 로그 | `~/Library/Logs/SquadAnalyzer/squad_analyzer.log` |
| 설정(`config.json` 등) | `~/Library/Application Support/SquadAnalyzer` |
| 캐시(승률 음원 · lol.ps) | `~/Library/Caches/SquadAnalyzer` |

### `--self-check` (GUI 없이 번들 · 런타임 점검)

```bash
"/Applications/SquadAnalyzer.app/Contents/MacOS/squad_analyzer" --self-check ~/Desktop/self_check.txt
cat ~/Desktop/self_check.txt
```

`ok=1` 이면 정상입니다. `ok=0` 이면 `reason=` 에 빠진 항목(pywebview · pyobjc · tkinter · afplay 등)이 적힙니다.
Finder 로 연 `.app` 은 터미널 출력이 없으므로 결과를 파일 경로로 받습니다.

### macOS 현재 동작 범위
- 일반 모드(pywebview + WKWebView)와 저사양 모드(`--low`, tkinter) 모두 동작합니다.
- 부팅 자동실행 · 트레이 아이콘 · 앱 내 자동 업데이트(새 버전 내려받기)는 아직 미지원입니다. 새 버전은
  Releases 에서 zip 을 다시 받아 교체해 주세요.
- 고스트 밴픽왕 웹 오버레이는 macOS 에서 꺼져 있습니다.

### 소스로 빌드 (macOS)
- 요구사항: macOS, Python 3.14.6(Tk 포함), `pip install -r requirements.txt`, `pip install pyinstaller==6.21.0`,
  비밀값 파일(`app_secrets.py`, `credentials.json.json` — 아래 "소스로 빌드하기" 와 동일).
- `desktop/icon.icns` 는 `desktop/yumi_avatar.png`(1024×1024)에서 16/32/64/128/256/512/1024 px 아이콘을 뽑아 만든 것입니다.

```bash
cd desktop
pyinstaller --clean --noconfirm squad_analyzer_mac.spec        # 내 맥의 파이썬 아키텍처 그대로
MAC_TARGET_ARCH=arm64 pyinstaller --clean --noconfirm squad_analyzer_mac.spec   # 아키텍처 명시(arm64 | x86_64)
# → dist/SquadAnalyzer.app
```

## 소스로 빌드하기

- 요구사항: Windows, Python 3.14 (`py -3.14`), `pip install -r requirements.txt`,
  `pip install pyinstaller==6.21.0`.
- 비밀값 파일을 직접 준비하세요(저장소엔 포함되지 않음):
  - `app_secrets.py` — `app_secrets.example.py` 를 복사해 Discord 웹훅 URL / IPC client id 를 채움
  - `credentials.json.json` — 구글 서비스계정 키(시트 접근용)
  - 선택: 실행 PC에 `token.txt`(봇 토큰) / `riot_key.txt`(Riot API 키)
- 빌드: `pyinstaller --clean squad_analyzer.spec` → `dist/squad_analyzer.exe`

## 비밀값 & CI

이 저장소에는 Discord 웹훅이나 구글 서비스계정 키가 **포함되어 있지 않습니다.**
공식 서명 릴리스는 GitHub Actions(`.github/workflows/build-sign-release.yml`)가
GitHub 저장소 Secrets 에서 값을 주입해 빌드합니다. 로컬 빌드는 위의 비밀값 파일을
직접 두면 됩니다.

### 릴리스 절차
1. `squad_analyzer.py` 의 `CURRENT_VERSION` 을 올리고 커밋
2. `vNN.NN` 태그를 푸시 (예: `git tag v81.23 && git push origin v81.23`)
3. CI가 빌드 → SignPath 서명 → 릴리스에 서명된 exe/zip 게시 + `version.txt` 갱신
   (CI가 태그값으로 `CURRENT_VERSION` 과 `version.txt` 를 동기화하므로 자동 업데이트가 정확히 동작)

## 코드 서명

서명은 SignPath Foundation 무료 OSS 프로그램으로 GitHub Actions 안에서 수행됩니다.
개인키는 SignPath 클라우드를 벗어나지 않으며, 메인테이너는 키를 보유하지 않습니다.

## 라이선스

[MIT](LICENSE)

## 관련

- Discord 내전 큐봇은 별도의 비공개 저장소에 있습니다.
- op.gg 스타일 전적검색 사이트(`index.html`)는 이 저장소의 GitHub Pages 로 제공됩니다.

## 법적 고지

SQUAD.GG isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
