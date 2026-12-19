"""示例页面对象：登录页（演示业务流封装，元素来自 locators/login_page.yaml）。"""
from pages.base_page import BasePage


class LoginPage(BasePage):
    page_name = "login_page"

    def login(self, username: str, password: str) -> None:
        self.proxy.input_text(self._loc("username_input"), username)
        self.proxy.input_text(self._loc("password_input"), password)
        self.proxy.click(self._loc("login_btn"))
