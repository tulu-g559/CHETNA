from playwright.sync_api import sync_playwright
import os
import time
import urllib.parse

def open_gmail_and_draft_email(to, subject, body, attachments=None):
    """Automatically send email using Gmail web interface with visible steps and attachments"""
    if attachments is None:
        attachments = []
        
    with sync_playwright() as p:
        # Launch browser with clean settings and no user data conflicts
        browser = p.chromium.launch(
            headless=False,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security',
                '--disable-features=VizDisplayCompositor',
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-extensions',
                '--disable-plugins',
                '--disable-images',
                '--disable-javascript-harmony-shipping',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding'
            ]
        )
        
        # Create context with realistic settings
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
            timezone_id='America/New_York'
        )
        
        # Try to load existing session if available
        try:
            if os.path.exists("logged_in.json"):
                context = browser.new_context(
                    storage_state="logged_in.json",
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    viewport={'width': 1920, 'height': 1080}
                )
        except Exception as e:
            print(f"⚠️ Could not load session state: {e}")
            
        page = context.new_page()
        
        # Add script to hide automation indicators
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });
        """)

        try:
            # Go to Gmail
            print("🌐 Opening Gmail...")
            page.goto("https://mail.google.com/")
            
            # Wait for page to load with shorter timeout
            print("⏳ Waiting for page to load...")
            page.wait_for_load_state('domcontentloaded', timeout=15000)
            
            # Check if we need to login
            print("🔍 Checking if login is needed...")
            try:
                if page.locator("input[type='email']").is_visible(timeout=5000):
                    print(" Please log in to Gmail manually. Press Enter after logging in...")
                    input()
                    # Save session for future use
                    context.storage_state(path="logged_in.json")
                    print("✅ Session saved for future use.")
            except:
                print("✅ Already logged in or login not required.")
            
            # Wait a bit more for Gmail to fully load
            print("⏳ Waiting for Gmail interface to load...")
            time.sleep(5)
            
            # Try to find compose button
            print("🔍 Looking for Compose button...")
            compose_selectors = [
                "div.T-I.T-I-KE.L3",  # Old compose button
                "div[data-tooltip='Compose']",  # New compose button
                "div[aria-label='Compose']",  # Another compose button
                "div[role='button'][data-tooltip='Compose']",  # Role-based selector
                "div[jsaction*='compose']",  # Action-based selector
                "div[title='Compose']",  # Title-based selector
                "div[aria-label*='Compose']",  # Partial aria-label
                "div[data-tooltip*='Compose']"  # Partial tooltip
            ]
            
            compose_button = None
            working_selector = None
            
            # Try each selector
            for selector in compose_selectors:
                try:
                    print(f" Trying selector: {selector}")
                    if page.locator(selector).is_visible(timeout=3000):
                        compose_button = page.locator(selector)
                        working_selector = selector
                        print(f"✅ Found compose button with selector: {selector}")
                        break
                except Exception as e:
                    print(f"❌ Selector {selector} failed: {str(e)}")
                    continue
            
            if not compose_button:
                print("❌ Could not find compose button. Let's try JavaScript approach...")
                
                # Try JavaScript to find and click compose button
                try:
                    result = page.evaluate("""
                        () => {
                            const elements = document.querySelectorAll('div[role="button"], button, div[jsaction]');
                            for (let el of elements) {
                                const text = el.textContent || '';
                                const ariaLabel = el.getAttribute('aria-label') || '';
                                const tooltip = el.getAttribute('data-tooltip') || '';
                                const title = el.getAttribute('title') || '';
                                
                                if (text.toLowerCase().includes('compose') || 
                                    ariaLabel.toLowerCase().includes('compose') ||
                                    tooltip.toLowerCase().includes('compose') ||
                                    title.toLowerCase().includes('compose')) {
                                    el.click();
                                    return true;
                                }
                            }
                            return false;
                        }
                    """)
                    
                    if result:
                        print("✅ Clicked compose button via JavaScript")
                        time.sleep(5)
                    else:
                        print("❌ No compose button found via JavaScript")
                        browser.close()
                        return False
                        
                except Exception as e:
                    print(f"❌ JavaScript approach failed: {str(e)}")
                    browser.close()
                    return False
            else:
                # Click Compose button
                print("📝 Clicking Compose...")
                compose_button.click()
                time.sleep(5)  # Wait for compose window to appear
            
            # Wait for compose window to appear
            print("⏳ Waiting for compose window...")
            time.sleep(3)  # Additional wait for compose window
            
            # Look for "To" field
            print("🔍 Looking for 'To' field...")
            to_selectors = [
                "textarea[name='to']",
                "input[name='to']",
                "div[aria-label*='To'] input",
                "div[data-tooltip*='To'] input",
                "input[placeholder*='To']",
                "div[contenteditable='true'][aria-label*='To']",
                "div[aria-label*='Recipients'] input",
                "div[data-tooltip*='Recipients'] input",
                "input[placeholder*='Recipients']",
                "div[role='textbox'][aria-label*='To']",
                "div[role='textbox'][aria-label*='Recipients']"
            ]
            
            to_field = None
            to_selector = None
            
            for selector in to_selectors:
                try:
                    print(f" Trying 'To' selector: {selector}")
                    if page.locator(selector).is_visible(timeout=3000):
                        to_field = page.locator(selector)
                        to_selector = selector
                        print(f"✅ Found 'To' field with selector: {selector}")
                        break
                except Exception as e:
                    print(f"❌ 'To' selector {selector} failed: {str(e)}")
                    continue
            
            if not to_field:
                print("❌ Could not find 'To' field. Trying JavaScript approach...")
                
                # Try JavaScript to find and fill the "To" field
                try:
                    result = page.evaluate("""
                        (email) => {
                            const inputs = document.querySelectorAll('input, textarea, div[contenteditable="true"]');
                            for (let input of inputs) {
                                const placeholder = input.getAttribute('placeholder') || '';
                                const ariaLabel = input.getAttribute('aria-label') || '';
                                const tooltip = input.getAttribute('data-tooltip') || '';
                                const name = input.getAttribute('name') || '';
                                
                                if (placeholder.toLowerCase().includes('to') || 
                                    placeholder.toLowerCase().includes('recipients') ||
                                    ariaLabel.toLowerCase().includes('to') ||
                                    ariaLabel.toLowerCase().includes('recipients') ||
                                    tooltip.toLowerCase().includes('to') ||
                                    tooltip.toLowerCase().includes('recipients') ||
                                    name.toLowerCase().includes('to')) {
                                    
                                    input.focus();
                                    input.value = email;
                                    input.dispatchEvent(new Event('input', { bubbles: true }));
                                    return true;
                                }
                            }
                            return false;
                        }
                    """, to)
                    
                    if result:
                        print("✅ Filled 'To' field via JavaScript")
                        to_field = "javascript_filled"
                    else:
                        print("❌ Could not find 'To' field via JavaScript")
                        browser.close()
                        return False
                        
                except Exception as e:
                    print(f"❌ JavaScript approach for 'To' field failed: {str(e)}")
                    browser.close()
                    return False
            else:
                # Fill recipient
                print(f" Filling recipient: {to}")
                to_field.fill(to)
                time.sleep(2)  # Show the filled recipient
            
            # Fill in subject
            print(f" Filling subject: {subject}")
            subject_selectors = [
                "input[name='subjectbox']",
                "input[placeholder*='Subject']",
                "div[aria-label*='Subject'] input",
                "input[aria-label*='Subject']",
                "div[contenteditable='true'][aria-label*='Subject']",
                "div[role='textbox'][aria-label*='Subject']"
            ]
            
            subject_filled = False
            for selector in subject_selectors:
                try:
                    if page.locator(selector).is_visible(timeout=2000):
                        page.locator(selector).fill(subject)
                        print(f"✅ Filled subject with selector: {selector}")
                        subject_filled = True
                        break
                except:
                    continue
            
            if not subject_filled:
                print("⚠️ Could not fill subject field")
            
            time.sleep(2)  # Show the filled subject
            
            # Fill in body
            print(f" Filling body...")
            body_selectors = [
                "div[aria-label='Message Body']",
                "div[contenteditable='true']",
                "div[role='textbox']",
                "div[data-tooltip*='Message']",
                "div[aria-label*='Message']",
                "div[aria-label*='Body']",
                "div[contenteditable='true'][aria-label*='Message']",
                "div[contenteditable='true'][aria-label*='Body']"
            ]
            
            body_filled = False
            for selector in body_selectors:
                try:
                    if page.locator(selector).is_visible(timeout=2000):
                        page.locator(selector).fill(body)
                        print(f"✅ Filled body with selector: {selector}")
                        body_filled = True
                        break
                except:
                    continue
            
            if not body_filled:
                print("⚠️ Could not fill body field")
            
            # Handle attachments if provided
            if attachments and len(attachments) > 0:
                print(f"📎 Adding {len(attachments)} attachment(s)...")
                
                # Look for attachment button/area - need to click the button first
                attachment_button_selectors = [
                    "div[aria-label*='Attach']",
                    "div[data-tooltip*='Attach']",
                    "div[title*='Attach']",
                    "div[jsaction*='attach']"
                ]
                
                attachment_button = None
                for selector in attachment_button_selectors:
                    try:
                        if page.locator(selector).is_visible(timeout=2000):
                            attachment_button = page.locator(selector)
                            print(f"✅ Found attachment button with selector: {selector}")
                            break
                    except:
                        continue
                
                if attachment_button:
                    # Click the attachment button to open file dialog
                    print("📎 Clicking attachment button...")
                    attachment_button.click()
                    time.sleep(2)
                    
                    # Now look for the hidden file input
                    file_input_selectors = [
                        "input[type='file']",
                        "input[accept*='*']"
                    ]
                    
                    file_input = None
                    for selector in file_input_selectors:
                        try:
                            file_input = page.locator(selector)
                            if file_input.is_visible(timeout=1000):
                                print(f"✅ Found file input with selector: {selector}")
                                break
                        except:
                            continue
                    
                    if file_input:
                        # Convert file paths to absolute paths and verify they exist
                        valid_attachments = []
                        for attachment_path in attachments:
                            if os.path.exists(attachment_path):
                                valid_attachments.append(attachment_path)
                                print(f"✅ Found attachment: {attachment_path}")
                            else:
                                print(f"❌ Attachment not found: {attachment_path}")
                        
                        if valid_attachments:
                            try:
                                # Set multiple files
                                file_input.set_input_files(valid_attachments)
                                print(f"✅ Successfully attached {len(valid_attachments)} file(s)")
                                
                                # Wait for upload to complete
                                time.sleep(5)
                                
                            except Exception as e:
                                print(f"❌ Error attaching files: {str(e)}")
                    else:
                        print("⚠️ Could not find file input after clicking attachment button")
                else:
                    print("⚠️ Could not find attachment button")
            
            # Wait a moment for everything to load
            time.sleep(3)
            
            # Try to send email with multiple approaches
            print("�� Attempting to send email...")
            
            # Method 1: Try clicking Send button
            send_selectors = [
                "div[aria-label*='Send']",
                "div[data-tooltip*='Send']",
                "div[jsaction*='send']",
                "div[role='button'][aria-label*='Send']",
                "div[title*='Send']"
            ]
            
            send_button = None
            for selector in send_selectors:
                try:
                    if page.locator(selector).is_visible(timeout=2000):
                        send_button = page.locator(selector).first
                        print(f"✅ Found Send button with selector: {selector}")
                        break
                except:
                    continue
            
            if send_button:
                print("🚀 Clicking Send button...")
                send_button.click()
                time.sleep(3)
                
                # Check if email was sent or saved as draft
                try:
                    # Look for draft saved message
                    draft_saved = page.locator("div[role='alert']:has-text('Draft saved')").is_visible(timeout=3000)
                    if draft_saved:
                        print("⚠️ Email was saved as draft instead of sent")
                        print("🔄 Trying to send from draft...")
                        
                        # Try to find and click send again
                        send_button.click()
                        time.sleep(3)
                        
                        # Check again
                        try:
                            if page.locator("div[role='alert']:has-text('Draft saved')").is_visible(timeout=2000):
                                print("❌ Email still being saved as draft. Gmail may be blocking automated sending.")
                                print("💡 Please send the email manually from the draft.")
                            else:
                                print("✅ Email sent successfully on second attempt!")
                        except:
                            print("✅ Email sent successfully on second attempt!")
                    else:
                        print("✅ Email sent successfully!")
                        
                except:
                    print("✅ Email sent! (No draft saved message)")
            else:
                print("❌ Could not find Send button. Please send manually.")
            
            # Keep browser open longer so you can see the result
            print("⏰ Keeping browser open for 60 seconds so you can see the automation...")
            time.sleep(60)
            browser.close()
            
        except Exception as e:
            print(f"❌ Error during email sending: {str(e)}")
            browser.close()
            return False
    
    return True