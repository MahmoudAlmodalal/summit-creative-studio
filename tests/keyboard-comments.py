"""Run against the local Summit site with Python Playwright and Chromium."""
import os
from playwright.sync_api import sync_playwright, expect

url = os.environ.get('SUMMIT_TEST_URL', 'http://127.0.0.1:8000')
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
    page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(url + '/') else route.abort())
    page.add_init_script("""
      const original = Storage.prototype.setItem;
      Storage.prototype.setItem = function (key, value) {
        if (key.startsWith('summit-comments:') && window.blockCommentWrites) {
          throw new DOMException('Synthetic storage error', 'QuotaExceededError');
        }
        return original.call(this, key, value);
      };
    """)
    page.goto(url + '/')
    toggle = page.get_by_role('checkbox', name='Toggle navigation')
    expect(toggle).to_have_count(1)
    expect(page.get_by_role('navigation', name='Primary navigation')).to_have_count(0)
    toggle.focus()
    page.keyboard.press('Space')
    expect(toggle).to_be_checked()
    page.keyboard.press('Tab')
    expect(page.get_by_role('link', name='Services', exact=True)).to_be_focused()
    page.keyboard.press('Escape')
    expect(toggle).to_be_focused()
    expect(toggle).not_to_be_checked()
    page.keyboard.press('Space')
    page.get_by_role('navigation', name='Primary navigation').get_by_role('link', name='Journal').click()
    expect(page).to_have_url(url + '/journal/index.html')

    page.goto(url + '/journal/the-case-for-a-point-of-view.html')
    def post(body):
        page.locator('[name=comment-name]').fill('Demo reader')
        page.locator('[name=comment-body]').fill(body)
        page.get_by_role('button', name='Post comment').click()
    post('First synthetic note')
    expect(page.get_by_text('First synthetic note')).to_be_visible()
    page.evaluate("window.blockCommentWrites = true")
    page.get_by_role('button', name='Remove', exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('could not be removed')
    expect(page.get_by_text('First synthetic note')).to_be_visible()
    page.evaluate("window.blockCommentWrites = false")
    post('Second synthetic note')
    page.reload()
    expect(page.get_by_text('First synthetic note')).to_be_visible()
    expect(page.get_by_text('Second synthetic note')).to_be_visible()
    print('Keyboard menu and failed-delete recovery passed in Chromium')
    browser.close()
