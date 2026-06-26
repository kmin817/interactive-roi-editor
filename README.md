## 📂 Directory Structure (디렉토리 구조)

이 프로그램을 정상적으로 실행하려면 지정된 폴더 구조와 샘플 데이터가 필요합니다. 코드를 다운로드한 후, 최상위 경로에 `config` 폴더를 생성하고 아래와 같은 구조로 이미지 파일과 JSON 설정 파일을 배치해 주세요.

```text
📦 Your-Project-Root
 ┣ 📜 interactive_roi_editor.py        # 메인 실행 파일 (현재 코드)
 ┗ 📂 config                           # 설정 및 데이터 폴더 (직접 생성 필요)
    ┣ 📂 songdoImages                  # 원본 CCTV 이미지 폴더
    ┃  ┣ 🖼️ CCTV01.jpg                 # (예시) CCTV 화면 이미지 파일
    ┃  ┗ 🖼️ CCTV02.jpg                 
    ┗ 📂 songdoJson                    # ROI 좌표 데이터 폴더
       ┗ 📄 roi_config_final.json      # (필수) 전체 ROI 좌표가 저장된 JSON 파일

```
📝 사전 준비 사항 (Prerequisites)
프로그램을 실행하기 전, 다음 파일들이 반드시 제 위치에 있어야 합니다.

1. **이미지 파일 (`config/songdoImages/`)**
   - `.jpg`, `.png`, `.jpeg` 형식의 CCTV 배경 이미지를 넣어주세요.
   - 이미지 파일의 이름(예: `CCTV01`)이 프로그램 내에서 식별되는 CCTV ID로 사용됩니다.

2. **JSON 파일 (`config/songdoJson/roi_config_final.json`)**
   - 위 이미지 파일 이름과 매칭되는 좌표 데이터가 저장된 JSON 파일이 필요합니다. 
   - 처음 시작할 때 파일이 비어있더라도 반드시 `{}` (빈 JSON 객체) 형태의 파일은 존재해야 프로그램이 정상적으로 로드됩니다.
