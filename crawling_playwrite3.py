# crawling_final.py
from playwright.sync_api import sync_playwright
import json
from datetime import datetime
import sys
import os

BASE_URL = "https://mall.epostbank.go.kr/IPDGDI0000.do?gds_cd=200000100101"

def crawl_with_playwright():
    """Playwright를 사용한 크롤링 (GitHub Actions 호환)"""
    
    with sync_playwright() as p:
        try:
            print("🌐 Playwright 브라우저 시작...")
            
            # GitHub Actions 환경 감지
            headless_mode = True
            args = ["--ignore-certificate-errors"]
            
            if os.getenv('GITHUB_ACTIONS'):
                args.extend(["--no-sandbox", "--disable-setuid-sandbox"])
            
            browser = p.chromium.launch(headless=headless_mode, args=args)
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
            
            rows = page.query_selector_all("table tr")
            print(f"  발견된 테이블 행: {len(rows)}개")
            
            found_maturity = False
            for i, row in enumerate(rows):
                cells = row.query_selector_all("td, th")
                texts = [cell.inner_text() for cell in cells]
                
                # "만기이자지급식" 섹션 찾기
                if len(texts) > 0 and '만기이자지급식' in texts[0]:
                    print(f"    ✓ '만기이자지급식' 섹션 발견")
                    found_maturity = True
                    continue
                
                # "만기이자지급식" 섹션 내에서 "1년~1년3개월미만" 찾기
                if found_maturity and len(texts) > 1 and '1년~1년3개월미만' in texts[0]:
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
                        print(f"\n✅ 크롤링 성공! 금리: {rate}%")
                        
                        browser.close()
                        return result
                
                if found_maturity and len(texts) > 0 and ('이자지급식' in texts[0] or '지급식' in texts[0]) and '만기이자지급식' not in texts[0]:
                    break
            
            browser.close()
            return {'status': 'failed', 'message': '금리 정보를 찾을 수 없습니다'}
        
        except Exception as e:
            print(f"❌ 크롤링 오류: {str(e)}")
            return {'status': 'error', 'message': str(e)}


if __name__ == "__main__":
    print("=" * 70)
    print("우체국 정기예금 금리 크롤러 (Playwright)")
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
