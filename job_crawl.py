import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import time

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

# 한글 폰트 설정
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

st.set_page_config(page_title="Recruit Searcher", layout="wide")

st.title("'데이터 분석' 채용 공고")

keyword = "데이터분석"

def crawl_saramin(keyword):
    encoded = keyword.replace(' ', '%20')
    url = f'https://www.saramin.co.kr/zf_user/search?search_area=main&search_done=y&search_optional_item=n&searchType=recently&searchword={encoded}'
    
    options = webdriver.ChromeOptions()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    options.add_experimental_option('excludeSwitches', ['enable-automation'])
    options.add_experimental_option('useAutomationExtension', False)
    
    service = Service(executable_path=ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    driver.get(url)
    time.sleep(3)
    
    html = driver.page_source
    soup = BeautifulSoup(html, 'html.parser')
    driver.quit()
    
    jobs = soup.find_all('div', class_='item_recruit')
    titles, coms, details, links = [], [], [], []
    base_url = "https://www.saramin.co.kr"
    
    for job in jobs:
        title = job.find('h2', class_='job_tit')
        com = job.find('strong', class_='corp_name')
        detail = job.find('div', class_='job_condition')
        link = job.find('h2', class_='job_tit').find('a') if job.find('h2', class_='job_tit') else None
        
        if title and com and detail and link:
            titles.append(title.text.strip())
            coms.append(com.text.strip())
            details.append(detail.text.strip())
            links.append(base_url + link.get('href'))
    
    return pd.DataFrame({
        'Site': ['Saramin'] * len(titles),
        'Col_Company': coms,
        'Col_Recruit': titles,
        'Col_detail': details,
        'Col_url': links
    })

def crawl_jobkorea(keyword):
    encoded = keyword.replace(' ', '%20')
    url = f'https://www.jobkorea.co.kr/Search/?stext={encoded}&tabType=recruit'
    
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    service = Service(executable_path=ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.get(url)
    time.sleep(3)
    
    html = driver.page_source
    soup = BeautifulSoup(html, 'html.parser')
    driver.quit()
    
    jobs = soup.find_all('div', class_='w-full')
    titles, coms, details, links = [], [], [], []
    base_url = "https://www.jobkorea.co.kr"
    
    for job in jobs:
        title = job.find('span', class_=lambda c: c and 'truncate' in c and 'font-semibold' in c and 'text-gray900' in c)
        com = job.find('span', class_=lambda c: c and 'truncate' in c and 'text-gray700' in c)
        link = job.find('a', href=True)
        detail = job.find('div', class_=lambda c: c and (
            'max-w-[643px]' in c or
            'max-w-[565px]' in c
        ))
        
        if title and com and link and detail:
            t = title.text.strip()
            c = com.text.strip()
            # 중복 제거
            if (t, c) not in zip(titles, coms):
                titles.append(t)
                coms.append(c)
                details.append(detail.text.strip())
                links.append(base_url + link.get('href'))
    
    return pd.DataFrame({
        'Site': ['Job_Korea'] * len(titles),
        'Col_Company': coms,
        'Col_Recruit': titles,
        'Col_detail': details,
        'Col_url': links
    })

if st.button("Recruit Searching"):
    with st.spinner("사람인 크롤링 중..."):
        try:
            df_saram = crawl_saramin(keyword)
            st.success(f"사람인: {len(df_saram)}건 수집 완료")
        except Exception as e:
            st.error(f"사람인 크롤링 실패: {e}")
            df_saram = pd.DataFrame(columns=['Site','Col_Company','Col_Recruit','Col_detail','Col_url'])
    
    with st.spinner("잡코리아 크롤링 중..."):
        try:
            df_jobkorea = crawl_jobkorea(keyword)
            st.success(f"잡코리아: {len(df_jobkorea)}건 수집 완료")
        except Exception as e:
            st.error(f"잡코리아 크롤링 실패: {e}")
            df_jobkorea = pd.DataFrame(columns=['Site','Col_Company','Col_Recruit','Col_detail','Col_url'])
    
    # 통합 데이터프레임
    df_total = pd.concat([df_saram, df_jobkorea], ignore_index=True)
    
    # 1. 통합 테이블
    st.subheader("채용 공고 목록")
    st.dataframe(df_total[['Site', 'Col_Company', 'Col_Recruit', 'Col_detail', 'Col_url']], width='stretch')
    
    # 2. 사이트별 Count/Ratio 테이블
    st.subheader("사이트별 공고 수")
    count_df = df_total.groupby('Site').size().reset_index(name='Count')
    count_df['Ratio'] = (count_df['Count'] / count_df['Count'].sum() * 100).round(2)
    st.dataframe(count_df, width='stretch')
    
    # 3. 파이차트
    st.subheader("Recruitment Ratio")
    fig, ax = plt.subplots(figsize=(5, 5))
    colors = ['#4A90D9', '#7EC8E3']
    ax.pie(
        count_df['Count'],
        labels=count_df['Site'],
        autopct='%1.1f%%',
        colors=colors,
        startangle=90,
        wedgeprops={'edgecolor': 'white', 'linewidth': 2}
    )
    ax.legend(count_df['Site'], loc='upper right')
    st.pyplot(fig)