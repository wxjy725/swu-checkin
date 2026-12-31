"""无人值守签到入口：读取环境变量中的账号密码，执行一次「今日签到」。

供 GitHub Actions 等自动化环境使用：不进入交互菜单，直接登录并提交签到，
签到结果以日志中的「签到结果：...」为准。
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src import workflow  # noqa: E402
from src.captcha import recognize_captcha  # noqa: E402
from src.errors import BusinessError, OutcomeUnknown, XuegongError  # noqa: E402


def choose_role(roles):
    """多角色账号默认选第一个；可用环境 SWUDK_ROLE 指定角色 ID 或名称。"""
    wanted = os.environ.get("SWUDK_ROLE", "").strip()
    if wanted:
        for role_id, name in roles:
            if wanted in (str(role_id), name):
                return role_id
    return roles[0][0]


def main() -> int:
    username = os.environ.get("SWU_USERNAME", "").strip()
    password = os.environ.get("SWU_PASSWORD", "")
    if not username or not password:
        print("缺少 SWU_USERNAME 或 SWU_PASSWORD 环境变量")
        return 2

    try:
        report = workflow.run_workflow(
            root=ROOT,
            username=username,
            password_provider=lambda: password,
            captcha_provider=recognize_captcha,
            mode="checkin",
            role_selector=choose_role,
        )
    except OutcomeUnknown as error:
        print("结果待核实：" + str(error))
        return 1
    except BusinessError as error:
        if "时间窗口" in str(error):
            print("当前不在签到时间窗口内，跳过：" + str(error))
            return 0
        print("签到失败：" + str(error))
        return 1
    except (XuegongError, ValueError, OSError) as error:
        print("签到失败：" + str(error))
        return 1

    attendance = report.get("attendance", {})
    user = report.get("user", {})
    print("学号：" + "****" + str(user.get("user_id", ""))[-2:])
    print("今日已签到：" + ("是" if attendance.get("already_signed") else "否"))
    print("签到时间窗口：" + ("开放" if attendance.get("in_time") else "关闭"))
    result = report.get("checkin_result")
    print("签到结果：" + {"signed": "签到成功，已回查确认",
                          "already_signed": "今天已经签到"}.get(result, str(result)))
    return 0 if result in {"signed", "already_signed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
