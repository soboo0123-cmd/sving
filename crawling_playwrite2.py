# crawling_playwright_fixed.py
from playwright.sync_api import sync_playwright
import json
from datetime import datetime
import sys

BASE_URL = "https://mall.epostbank.go.kr/IPDGDI0000.do?gds_cd=200000100101"

def crawl_with_playwright():
    """Playwright를 사용한 크롤링"""
    
    with sync_playwright() as p:
        try:
            print("🌐 Playwright 브라우저 시작...")
            browser = p.chromium.launch(headless=True, args=["--ignore-certificate-errors"])
            page = browser.new_page()
            
            print("📡 정기예금 페이지 로드 중...")
            page.goto(BASE_URL, wait_until='networkidle')
            print("  ✓ 페이지 로드 완료")
            
            print("📊 금리 탭 클릭...")
            page.click("a:has-text('금리')")
            page.wait_for_timeout(2000)
            print("  ✓ 금리 탭 클릭 완료")
            
            # 테이블 내용 추출
            print("🔍 금리 정보 파싱 중...")
            
            # 모든 행 가져오기
            rows = page.query_selector_all("table tr")
            print(f"  발견된 테이블 행: {len(rows)}개")
            
            found_maturity = False
            for i, row in enumerate(rows):
                cells = row.query_selector_all("td, th")
                texts = [cell.inner_text() for cell in cells]
                
                print(f"    행 {i}: {texts}")  # 디버깅용
                
                # "만기이자지급식" 섹션 찾기
                if len(texts) > 0 and '만기이자지급식' in texts[0]:
                    print(f"    ✓ '만기이자지급식' 섹션 발견 (행 {i})")
                    found_maturity = True
                    continue  # 다음 행으로
                
                # "만기이자지급식" 섹션 내에서 "1년~1년3개월미만" 찾기
                if found_maturity and len(texts) > 1 and '1년~1년3개월미만' in texts[0]:
                    print(f"    ✓ '1년~1년3개월미만' 발견 (행 {i})")
                    
                    # 금리는 texts[1]에 있음!
                    rate = texts[1]
                    
                    if rate and rate != '-':
                        result = {
                            'status': 'success',
                            'rate': rate,
                            'product': '정기예금',
                            'type': '만기이자지급식',
                            'period': '1년',
                            'timestamp': datetime.now().isoformat(),
                            'url': BASE_URL
                        }
                        print(f"\n✅ 크롤링 성공!")
                        print(f"   금리: {rate}%")
                        
                        browser.close()
                        return result
                
                # 다른 섹션 시작되면 "만기이자지급식" 플래그 해제
                if found_maturity and len(texts) > 0 and ('이자지급식' in texts[0] or '지급식' in texts[0]) and '만기이자지급식' not in texts[0]:
                    print(f"    ℹ️ 새로운 섹션 시작 (행 {i})")
                    break
            
            browser.close()
            return {'status': 'failed', 'message': '금리 정보를 찾을 수 없습니다'}
        
        except Exception as e:
            print(f"❌ 크롤링 오류: {str(e)}")
            return {'status': 'error', 'message': str(e)}


if __name__ == "__main__":
    print("=" * 70)
    print("우체국 정기예금 금리 크롤러 (Playwright - 수정 버전)")
    print("=" * 70)
    print()
    
    result = crawl_with_playwright()
    
    print("\n" + "=" * 70)
    print("📊 최종 결과:")
    print("=" * 70)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
    with open('rate_data.json', 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("\n💾 결과가 rate_data.json에 저장되었습니다")
    
    sys.exit(0 if result['status'] == 'success' else 1)
