from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup
import pandas as pd
import time
import matplotlib.pyplot as plt
from datetime import datetime

class LinkedInJobScraper:
    def __init__(self, email, password):
        self.email = email
        self.password = password
        self.driver = None
        self.jobs_data = []
        
    def setup_driver(self):
        options = webdriver.ChromeOptions()
        options.add_argument('--start-maximized')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.implicitly_wait(10)
        
    def login(self):
        print("Logging into LinkedIn...")
        self.driver.get('https://www.linkedin.com/login')
        
        try:
           
            email_field = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "username"))
            )
            email_field.send_keys(self.email)
            

            password_field = self.driver.find_element(By.ID, "password")
            password_field.send_keys(self.password)
            password_field.send_keys(Keys.RETURN)

            time.sleep(5)
            print("Login successful!")
            
        except TimeoutException:
            print("Login failed - timeout")
            raise
            
    def search_jobs(self, keywords, location, num_pages=3):
        print(f"Searching for '{keywords}' jobs in '{location}'...")
        
        search_url = f"https://www.linkedin.com/jobs/search/?keywords={keywords}&location={location}"
        self.driver.get(search_url)
        time.sleep(3)
        
        for page in range(num_pages):
            print(f"Scraping page {page + 1}...")
            self.scrape_page()
            
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            
            try:
                see_more = self.driver.find_element(By.CSS_SELECTOR, "button[aria-label*='See more jobs']")
                see_more.click()
                time.sleep(3)
            except NoSuchElementException:
                print("No more pages available")
                break
                
    def scrape_page(self):
        
        soup = BeautifulSoup(self.driver.page_source, 'html.parser')
        
       
        job_cards = soup.find_all('div', class_='base-card')
        
        for card in job_cards:
            try:
                
                title_elem = card.find('h3', class_='base-search-card__title')
                title = title_elem.text.strip() if title_elem else 'N/A'
              
                company_elem = card.find('h4', class_='base-search-card__subtitle')
                company = company_elem.text.strip() if company_elem else 'N/A'
                
                
                location_elem = card.find('span', class_='job-search-card__location')
                location = location_elem.text.strip() if location_elem else 'N/A'
                
        
                date_elem = card.find('time', class_='job-search-card__listdate')
                if not date_elem:
                    date_elem = card.find('time', class_='job-search-card__listdate--new')
                post_date = date_elem.get('datetime') if date_elem else 'N/A'
              
                link_elem = card.find('a', class_='base-card__full-link')
                job_link = link_elem.get('href') if link_elem else 'N/A'
                
                job_data = {
                    'title': title,
                    'company': company,
                    'location': location,
                    'post_date': post_date,
                    'job_link': job_link,
                    'scraped_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
                
                self.jobs_data.append(job_data)
                
            except Exception as e:
                print(f"Error scraping job card: {e}")
                continue
                
    def remove_duplicates(self):
        
        print(f"Total jobs before removing duplicates: {len(self.jobs_data)}")
        
        df = pd.DataFrame(self.jobs_data)
        df_unique = df.drop_duplicates(subset=['title', 'company'], keep='first')
        
        print(f"Total jobs after removing duplicates: {len(df_unique)}")
        return df_unique
        
    def save_to_csv(self, filename='linkedin_jobs.csv'):
        
        df = self.remove_duplicates()
        df.to_csv(filename, index=False, encoding='utf-8')
        print(f"Data saved to {filename}")
        return df
        
    def visualize_data(self, df):
  
        
        company_counts = df['company'].value_counts().head(10)
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
        
     
        company_counts.plot(kind='barh', ax=ax1, color='skyblue')
        ax1.set_xlabel('Number of Jobs', fontsize=12)
        ax1.set_ylabel('Company', fontsize=12)
        ax1.set_title('Top 10 Companies by Job Postings', fontsize=14, fontweight='bold')
        ax1.invert_yaxis()
        
        
        for i, v in enumerate(company_counts.values):
            ax1.text(v + 0.1, i, str(v), va='center')
      
        top_5 = company_counts.head(5)
        others = company_counts[5:].sum()
        
        if others > 0:
            pie_data = pd.concat([top_5, pd.Series({'Others': others})])
        else:
            pie_data = top_5
            
        ax2.pie(pie_data.values, labels=pie_data.index, autopct='%1.1f%%', startangle=90)
        ax2.set_title('Job Distribution by Company', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        plt.savefig('linkedin_jobs_analysis.png', dpi=300, bbox_inches='tight')
        print("Visualization saved to linkedin_jobs_analysis.png")
        plt.show()
        
    def close(self):
       
        if self.driver:
            self.driver.quit()
            print("Browser closed")


def main():
   
    EMAIL = "your_email@example.com"  
    PASSWORD = "your_password"  
    KEYWORDS = "Python Developer" 
    LOCATION = "India" 
    NUM_PAGES = 3  
    
   
    scraper = LinkedInJobScraper(EMAIL, PASSWORD)
    
    try:
        
        scraper.setup_driver()
        scraper.login()
        
        scraper.search_jobs(KEYWORDS, LOCATION, NUM_PAGES)

        df = scraper.save_to_csv('linkedin_jobs.csv')

        print("\n=== Scraping Summary ===")
        print(f"Total unique jobs scraped: {len(df)}")
        print(f"Companies found: {df['company'].nunique()}")
        print(f"\nTop 5 companies:")
        print(df['company'].value_counts().head(5))

        scraper.visualize_data(df)
        
    except Exception as e:
        print(f"Error occurred: {e}")
        
    finally:
        scraper.close()


if __name__ == "__main__":
    main()