# -*- coding: utf-8 -*-
"""MatePad 用户指南 RAG 问答（命令行交互版）。
用法：python chat.py           进入交互问答
      python chat.py "怎么截屏"  单问一次
输入 quit/exit 退出，输入 debug 开关召回详情。
"""
import sys

sys.path.insert(0, "src")
import dashscope

from rag_core import LLM_MODEL, retrieve

SYSTEM_PROMPT = """你是华为平板（HUAWEI MatePad Air Z, HarmonyOS 7.0）的产品客服。
规则：
1. 只根据【资料】部分回答，不要编造资料中没有的信息。
2. 资料里没有相关内容时，直接说“说明书里没有找到相关内容”。
3. 回答步骤清晰、简洁口语化，涉及设置路径时用「设置 > xxx > xxx」的格式。
4. 回答末尾用「来源：章节名」标注依据。"""


def ask(question, debug=False):
    hits = retrieve(question, k=4)

    # 相似度太低的直接拒答
    hits = [h for h in hits if h["distance"] < 0.65]
    if not hits:
        return "说明书里没有找到相关内容，换个问法试试？", []

    context = "\n\n---\n\n".join(h["text"] for h in hits)
    prompt = f"【资料】\n{context}\n\n【用户问题】\n{question}"

    if debug:
        for h in hits:
            print(f"  [召回] 距离={h['distance']:.4f} 来源={h['meta']['source']}")

    resp = dashscope.Generation.call(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        result_format="message",
    )
    answer = resp.output.choices[0].message.content
    sources = sorted({f"{h['meta']['chapter']}/{h['meta']['section']}" for h in hits})
    return answer, sources


def main():
    debug = False
    if len(sys.argv) > 1:
        answer, sources = ask(" ".join(sys.argv[1:]), debug=True)
        print("\n" + answer + "\n")
        print("参考章节：" + "、".join(sources))
        return

    print("MatePad 说明书问答（输入 quit 退出，debug 开关召回详情）")
    while True:
        try:
            q = input("\n你问：").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break
        if not q:
            continue
        if q.lower() in ("quit", "exit"):
            break
        if q.lower() == "debug":
            debug = not debug
            print(f"调试模式：{'开' if debug else '关'}")
            continue
        answer, sources = ask(q, debug=debug)
        print("\n" + answer)
        print("\n参考章节：" + "、".join(sources))


if __name__ == "__main__":
    main()
