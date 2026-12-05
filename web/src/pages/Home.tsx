import { useEffect, useRef, useState } from "react"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { Badge } from "@/components/ui/badge"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { SendHorizonal, BookOpenText, Loader2, User } from "lucide-react"

type Message = {
  role: "user" | "assistant"
  content: string
  sources?: string[]
}

const SUGGESTIONS = [
  "怎么截屏？",
  "怎么设置护眼模式？",
  "如何分屏操作？",
  "手写笔怎么用？",
  "怎么投屏到电视？",
  "如何录屏？",
]

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages, loading])

  async function send(text: string) {
    const q = text.trim()
    if (!q || loading) return
    setInput("")
    setMessages((m) => [...m, { role: "user", content: q }])
    setLoading(true)
    try {
      const res = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q }),
      })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const data = await res.json()
      setMessages((m) => [
        ...m,
        { role: "assistant", content: data.answer, sources: data.sources },
      ])
    } catch (e) {
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          content:
            "⚠️ 后端服务未启动或网络异常。请先运行：\n`python server.py`（项目根目录，端口 8000）",
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  function renderContent(content: string) {
    // 简单格式化：**粗体**、换行、数字列表
    const lines = content.split("\n")
    return lines.map((line, i) => {
      const parts = line.split(/(\*\*[^*]+\*\*)/g)
      const rendered = parts.map((p, j) =>
        p.startsWith("**") && p.endsWith("**") ? (
          <strong key={j} className="font-semibold text-foreground">
            {p.slice(2, -2)}
          </strong>
        ) : (
          p
        )
      )
      return (
        <p key={i} className={line.trim() === "" ? "h-3" : "leading-relaxed"}>
          {rendered}
        </p>
      )
    })
  }

  return (
    <div className="flex h-screen flex-col bg-gradient-to-b from-slate-50 to-slate-100 dark:from-slate-950 dark:to-slate-900">
      {/* 头部 */}
      <header className="border-b bg-white/80 backdrop-blur dark:bg-slate-950/80">
        <div className="mx-auto flex max-w-3xl items-center gap-3 px-4 py-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-red-500 to-rose-600 text-white shadow">
            <BookOpenText className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-base font-bold leading-tight">
              HUAWEI MatePad 智能说明书
            </h1>
            <p className="text-xs text-muted-foreground">
              RAG 检索增强问答 · 基于 HarmonyOS 7.0 官方用户指南
            </p>
          </div>
        </div>
      </header>

      {/* 消息区 */}
      <ScrollArea className="flex-1">
        <div className="mx-auto max-w-3xl space-y-5 px-4 py-6">
          {messages.length === 0 && (
            <div className="flex flex-col items-center py-16 text-center">
              <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-red-500 to-rose-600 text-white shadow-lg">
                <BookOpenText className="h-8 w-8" />
              </div>
              <h2 className="mb-2 text-xl font-bold">想了解 MatePad 的什么功能？</h2>
              <p className="mb-6 max-w-md text-sm text-muted-foreground">
                我把整本《HUAWEI MatePad Air Z 用户指南》切成了 1000+
                个知识块存入向量库，你直接用自然语言提问就行。
              </p>
              <div className="flex flex-wrap justify-center gap-2">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => send(s)}
                    className="rounded-full border bg-white px-4 py-2 text-sm transition-colors hover:border-red-400 hover:text-red-600 dark:bg-slate-900"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div
              key={i}
              className={`flex gap-3 ${msg.role === "user" ? "justify-end" : ""}`}
            >
              {msg.role === "assistant" && (
                <Avatar className="h-8 w-8 shrink-0">
                  <AvatarFallback className="bg-gradient-to-br from-red-500 to-rose-600 text-white text-xs">
                    AI
                  </AvatarFallback>
                </Avatar>
              )}
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm shadow-sm ${
                  msg.role === "user"
                    ? "rounded-br-sm bg-red-600 text-white"
                    : "rounded-tl-sm border bg-white dark:bg-slate-900"
                }`}
              >
                <div
                  className={
                    msg.role === "user"
                      ? "whitespace-pre-wrap"
                      : "text-slate-700 dark:text-slate-200"
                  }
                >
                  {renderContent(msg.content)}
                </div>
                {msg.sources && msg.sources.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1.5 border-t pt-2">
                    {msg.sources.map((s) => (
                      <Badge
                        key={s}
                        variant="secondary"
                        className="text-xs font-normal"
                      >
                        📄 {s}
                      </Badge>
                    ))}
                  </div>
                )}
              </div>
              {msg.role === "user" && (
                <Avatar className="h-8 w-8 shrink-0">
                  <AvatarFallback>
                    <User className="h-4 w-4" />
                  </AvatarFallback>
                </Avatar>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex gap-3">
              <Avatar className="h-8 w-8 shrink-0">
                <AvatarFallback className="bg-gradient-to-br from-red-500 to-rose-600 text-white text-xs">
                  AI
                </AvatarFallback>
              </Avatar>
              <div className="flex items-center gap-2 rounded-2xl rounded-tl-sm border bg-white px-4 py-3 text-sm text-muted-foreground dark:bg-slate-900">
                <Loader2 className="h-4 w-4 animate-spin" />
                正在检索说明书并生成回答…
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      </ScrollArea>

      {/* 输入区 */}
      <div className="border-t bg-white/80 backdrop-blur dark:bg-slate-950/80">
        <div className="mx-auto max-w-3xl px-4 py-3">
          <div className="flex items-end gap-2">
            <Textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault()
                  send(input)
                }
              }}
              placeholder="输入你的问题，例如：怎么截屏？（Enter 发送，Shift+Enter 换行）"
              className="max-h-32 min-h-[44px] flex-1 resize-none"
              rows={1}
            />
            <Button
              onClick={() => send(input)}
              disabled={loading || !input.trim()}
              size="icon"
              className="h-[44px] w-[44px] shrink-0 bg-red-600 hover:bg-red-700"
            >
              <SendHorizonal className="h-5 w-5" />
            </Button>
          </div>
          <p className="mt-2 text-center text-xs text-muted-foreground">
            回答仅基于说明书内容，来源章节会在回答下方标注
          </p>
        </div>
      </div>
    </div>
  )
}
