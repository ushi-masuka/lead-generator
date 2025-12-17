from playwright.sync_api import sync_playwright
import pandas as pd
import time

def scrape_google_maps(search_term, total_needed=10):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        
        print(f"📍 Searching for: {search_term}")
        page.goto("https://www.google.com/maps", timeout=60000)
        
        # 3. Input Search Term
        page.wait_for_selector('input#searchboxinput')
        page.locator('input#searchboxinput').fill(search_term)
        page.keyboard.press("Enter")
        
        # 4. Wait for results to load
        page.wait_for_selector('div[role="feed"]', timeout=10000)
        
        # 5. Scroll to load more results
        feed_locator = page.locator('div[role="feed"]')
        print("🔄 Scrolling to load results...")
        
        found_listings = 0
        while found_listings < total_needed:
            feed_locator.evaluate("element => element.scrollBy(0, 1000)")
            page.wait_for_timeout(2000)
            listings = page.locator('div[role="article"]').all()
            found_listings = len(listings)
            if found_listings >= total_needed:
                break
            if page.locator("text=You've reached the end of the list").is_visible():
                break

        print(f"✅ Found {len(listings)} listings. Extracting data...")

        results = []
        # Limit to the number needed
        for idx, listing in enumerate(listings[:total_needed]):
            try:
                # 1. Get Basic Info from the list item first
                # We scrape the text BEFORE clicking to ensure we have a fallback name
                text_content = listing.inner_text().split('\n')
                name = text_content[0] if len(text_content) > 0 else "Unknown"

                # 2. Click the listing to open side panel
                listing.click()
                
                # 3. Wait for the side panel to load
                # THE FIX: We specifically look for the panel that has the aria-label of the business
                # OR simpler: we grab the 'last' main role, which is the newly opened panel.
                page.wait_for_timeout(2000) # Give it a moment to slide in
                
                # Using .last matches the most recently opened panel (the details view)
                side_panel = page.locator('div[role="main"]').last
                
                # Extract Website
                website = "N/A"
                # Look for link with 'website' icon or pattern
                # We search inside the side_panel only
                links = side_panel.locator('a[href^="http"]').all()
                for link in links:
                    href = link.get_attribute('href')
                    # Google Maps website buttons usually don't have "google.com" in the main link
                    if href and "google.com" not in href:
                        website = href
                        break

                # Extract Phone
                phone = "N/A"
                # Look for the button that starts with "Phone:" in aria-label
                phone_btn = side_panel.locator('button[data-item-id^="phone"]')
                if phone_btn.count() > 0:
                    phone = phone_btn.first.get_attribute('aria-label')
                    phone = phone.replace('Phone: ', '').strip() if phone else "N/A"
                
                data = {
                    "Name": name,
                    "Website": website,
                    "Phone": phone
                }
                results.append(data)
                print(f"   [{idx+1}] Extracted: {name} | 📞 {phone}")

            except Exception as e:
                # Print error but don't crash
                print(f"   ⚠️ Error extracting item {idx}: {e}")

        browser.close()
        return results

# --- RUN IT ---
if __name__ == "__main__":
    target_niche = "Gyms in Delhi" 
    leads = scrape_google_maps(target_niche, total_needed=10)

    if leads:
        df = pd.DataFrame(leads)
        df.to_csv("leads.csv", index=False,mode='a')
        print("\n🎉 Done! Saved to leads.csv")
        print(df)
    else:
        print("\n❌ No leads were extracted. Check the error logs above.")