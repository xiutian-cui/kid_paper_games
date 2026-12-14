# kid_paper_games

**中文** | [English](#english)

给孩子做可打印的纸上游戏。现在有：**自由涂色**和**数字涂色**（迷宫、数学题等以后陆续加）。

你不用自己操作。把这个仓库交给你的 AI agent，它会先问你几个问题，然后生成图、排版，最后交给你一份 PDF，打印出来就能用。

## 怎么用

1. 准备一个能**运行 Python** 并且能**生成图片**的 AI agent，比如 Codex。
2. 把这个仓库下载到电脑上，在仓库目录里打开你的 agent。
3. 跟它说一句，比如：

   > 读一下 README.md，用 coloring-numbers 给我做一本圣诞节的数字涂色本。

它会问你主题、页数、孩子年龄、页面文字用中文、英文还是中英双语、标题、纸张大小。用英文或法文跟它说，页面就默认是英文或法文。答完就等着拿 PDF。

## 能做什么

| skill | 内容 |
|---|---|
| `skills/coloring-free` | 自由涂色：只有线稿，每页有标题和写名字的横线 |
| `skills/coloring-numbers` | 数字涂色：每块印数字，角上有颜色对照表，另附答案 PDF |

- **页面文字只支持三种语言：中文、英文、法文**，另外可以选中英双语。用别的语言跟 agent 说话，页面会用英文。
- 主题随意：圣诞、动物、海洋、恐龙、太空、生日都有现成的场景，别的主题 agent 会自己想。
- 可以一次给几个孩子各出一本，标题写上各自的名字。
- 支持 US Letter 和 A4。

## 安全

agent 能做什么、不能做什么，写在 [PERMISSIONS.md](PERMISSIONS.md)：只在第一次安装 Python 包时联网，之后只读写这个仓库的 `work/` 目录。任何超出这个范围的请求都不要批准。只从官方仓库下载：https://github.com/xiutian-cui/kid_paper_games

## 其他

- 生图用的是你自己 agent 的额度，这个项目不收钱，也不需要任何账号。
- 这是个人项目，不保证回复 Issue。欢迎 fork 了自己改。
- MIT 许可证，按原样提供，不作任何担保（见 [LICENSE](LICENSE)）。
- 打印出来的每页底部有一行小字写着本项目的名字和地址。

---

<a name="english"></a>
# English

Printable paper activities for kids. Available now: **free coloring** and
**color-by-number** (mazes, math worksheets and more to come).

You don't run anything yourself. Give this repository to your AI agent; it asks you a
few questions, generates the pictures, lays out the pages and hands you a PDF ready
to print.

## How to use

1. Use an AI agent that can **run Python** and **generate images**, such as Codex.
2. Download this repository and open your agent in its folder.
3. Tell it, for example:

   > Read README.md and use coloring-numbers to make me a Christmas color-by-number book.

It will ask about the theme, number of pages, the child's age, the title and the paper
size. Pages come in the language you write in (English or French); Chinese-speaking
parents are asked whether they want Chinese, English or bilingual pages.

## What it makes

| skill | output |
|---|---|
| `skills/coloring-free` | Free coloring: line drawings, a title and a name line on each page |
| `skills/coloring-numbers` | Color by number: numbered areas, a color key, and a separate answer-key PDF |

- **Pages support only three languages: Chinese, English and French**, plus a Chinese + English
  bilingual option. If you write in any other language, pages come out in English.
- Any theme: ready-made scene ideas for Christmas, animals, ocean, dinosaurs, space and
  birthdays; the agent invents scenes for anything else.
- One book per child in a single run, each titled with the child's name.
- US Letter and A4.

## Safety

What the agent may and may not do is listed in [PERMISSIONS.md](PERMISSIONS.md):
network only once to install Python packages, then reading and writing only inside
this repository's `work/` folder. Do not approve anything beyond that. Download only
from the official repository: https://github.com/xiutian-cui/kid_paper_games

## Notes

- Images are generated with your own agent's quota. This project is free and needs no account.
- This is a personal project; issues may not get a reply. Forks are welcome.
- MIT licensed, provided "as is", without warranty (see [LICENSE](LICENSE)).
- Each printed page carries a small line with this project's name and address.
