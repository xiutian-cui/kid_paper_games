# kid_paper_games

**中文** | [English](#english) | [☕ 请我喝杯咖啡 / Buy me a coffee](https://buymeacoffee.com/xiutiancui)

我家孩子想要涂色本，我就给孩子做了一个能自己出涂色本的小工具，顺便分享出来。你可以用它给自己的孩子做。

现在有：**自由涂色**、**数字涂色**和**连点画**。迷宫、数学题这些，等我家孩子想玩了再加。

你不用自己操作。装好 Codex（或者其他能运行 Python、能生成图片的 AI agent），把这个仓库交给它，它会先问你几个问题，然后生成图、排版，最后交给你一份 PDF，打印出来就能用。

## 怎么用

1. **安装 Codex**：从 OpenAI 官网下载 Codex 应用（Mac 和 Windows 都有）：https://developers.openai.com/codex/app 。用你的 ChatGPT 账号登录就行，ChatGPT 的各档套餐都包含 Codex。
2. **在 Codex 里选一个文件夹**：比如在桌面新建一个空文件夹「涂色本」，在 Codex 里打开它。
3. **把下面这句话复制给 Codex**：

   > 把 https://github.com/xiutian-cui/kid_paper_games 下载到这个文件夹，读一下它的 README.md，然后用 coloring-numbers 给我做一本圣诞节的数字涂色本。

   Codex 会自己下载这个项目。第一次下载项目和安装 Python 包时，它可能请你批准联网，点同意就行。

4. **回答它的问题**：它会问主题、页数、孩子年龄、页面文字用中文、英文还是中英双语、标题、纸张大小。答完就等着拿 PDF。

以后再做新的，在同一个文件夹里说「用 kid_paper_games 的 coloring-free 做一本恐龙涂色本」就行，不用再下载。它会记住你上次选的语言和纸张。

电脑上需要有 Python 3。没有的话，Codex 会告诉你去哪里下载安装。

## 能做什么

先看看成品：[作品示例](demos/README.md)（一个画变游戏、两本圣诞涂色本）。

| skill | 内容 |
|---|---|
| `skills/coloring-free` | 自由涂色：只有线稿，每页有标题和写名字的横线 |
| `skills/coloring-numbers` | 数字涂色：每块印数字，角上有颜色对照表，另附答案 PDF |
| `skills/dot-to-dot` | 连点画：外轮廓换成带编号的点，形象和点数由你定，另附连好的答案 PDF |
| `skills/drawing-game` | 画变游戏：把孩子的一张画做成在这张纸上玩的学习小游戏，平板扫码就能玩。要和 agent 来回改几轮 |

- **页面文字只支持三种语言：中文、英文、法文**，另外可以选中英双语。用别的语言跟 agent 说话，页面会用英文。
- 主题随意：圣诞、动物、海洋、恐龙、太空、生日都有现成的场景，别的主题 agent 会自己想。
- 可以一次给几个孩子各出一本，标题写上各自的名字。
- 支持 US Letter 和 A4。

## 安全

agent 能做什么、不能做什么，写在 [PERMISSIONS.md](PERMISSIONS.md)：只在第一次下载本项目、安装 Python 包时联网，之后只读写这个仓库的 `work/` 目录。任何超出这个范围的请求都不要批准。只从官方仓库下载：https://github.com/xiutian-cui/kid_paper_games

## 其他

- 生图用的是你自己 agent 的额度。这个项目免费使用，也不需要任何账号。
- 孩子玩得开心的话，可以[请我喝杯咖啡](https://buymeacoffee.com/xiutiancui) ☕，完全自愿。
- 这是给自家孩子做的个人项目，不接需求，不保证回复 Issue。欢迎 fork 了自己改。
- MIT 许可证，按原样提供，不作任何担保（见 [LICENSE](LICENSE)）。
- 东西都是你用这个工具自己做的，内容由你负责，包括里面用到的图片和角色。给自家孩子玩就好；要公开分享，先确认你有权分享。
- 打印出来的每页底部有一行小字写着本项目的名字和地址。

---

<a name="english"></a>
# English

My kids wanted coloring books, so I made a small tool that makes them, and I'm sharing it
in case it helps. Use it to make your own for your children.

Available now: **free coloring**, **color-by-number** and **dot-to-dot**. Mazes, math worksheets and more
will come when my kids want them.

You don't run anything yourself. Install Codex (or another AI agent that can run Python
and generate images), give it this repository; it asks you a
few questions, generates the pictures, lays out the pages and hands you a PDF ready
to print.

## How to use

1. **Install Codex**: download the Codex app from OpenAI (Mac and Windows):
   https://developers.openai.com/codex/app . Sign in with your ChatGPT account; every
   ChatGPT plan includes Codex.
2. **Pick a folder in Codex**: for example create an empty folder "Coloring" on your
   desktop and open it in Codex.
3. **Paste this to Codex**:

   > Download https://github.com/xiutian-cui/kid_paper_games into this folder, read its README.md, then use coloring-numbers to make me a Christmas color-by-number book.

   Codex downloads the project itself. The first time, it may ask you to approve
   network access for the download and for installing Python packages; approve it.

4. **Answer its questions**: theme, number of pages, the child's age, the title and the
   paper size. Pages come in the language you write in (English or French);
   Chinese-speaking parents are asked whether they want Chinese, English or bilingual
   pages. Then wait for the PDF.

Next time, in the same folder, just say "use kid_paper_games' coloring-free to make a
dinosaur coloring book"; no new download needed. It remembers your language and paper size.

Your computer needs Python 3. If it is missing, Codex will tell you where to get it.

## What it makes

See finished examples first: [Demos](demos/README.md) (a drawing game and two Christmas coloring books).

| skill | output |
|---|---|
| `skills/coloring-free` | Free coloring: line drawings, a title and a name line on each page |
| `skills/coloring-numbers` | Color by number: numbered areas, a color key, and a separate answer-key PDF |
| `skills/dot-to-dot` | Dot-to-dot: the outline becomes numbered dots; you choose the pictures and the number of dots; a separate answer PDF shows them finished |
| `skills/drawing-game` | Drawing game: turns a photo of your child's drawing into a small learning game played on that paper; a tablet plays it by scanning a QR code. Expect a few rounds of changes with the agent |

- **Pages support only three languages: Chinese, English and French**, plus a Chinese + English
  bilingual option. If you write in any other language, pages come out in English.
- Any theme: ready-made scene ideas for Christmas, animals, ocean, dinosaurs, space and
  birthdays; the agent invents scenes for anything else.
- One book per child in a single run, each titled with the child's name.
- US Letter and A4.

## Safety

What the agent may and may not do is listed in [PERMISSIONS.md](PERMISSIONS.md):
network only once, to download this project and install Python packages, then reading and writing only inside
this repository's `work/` folder. Do not approve anything beyond that. Download only
from the official repository: https://github.com/xiutian-cui/kid_paper_games

## Notes

- Images are generated with your own agent's quota. This project is free and needs no account.
- If your kids enjoyed it, you can [buy me a coffee](https://buymeacoffee.com/xiutiancui) ☕. Entirely optional.
- This is a personal project made for my own kids. I don't take feature requests, and issues may not get a reply. Forks are welcome.
- MIT licensed, provided "as is", without warranty (see [LICENSE](LICENSE)).
- You make everything yourself with this tool, and you are responsible for what you make, including any pictures and characters in it. It is meant for your own children; before sharing anything publicly, make sure you have the right to.
- Each printed page carries a small line with this project's name and address.
