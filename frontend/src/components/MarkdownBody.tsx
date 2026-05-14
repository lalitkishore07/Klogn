import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import hljs from "highlight.js/lib/core";
import python from "highlight.js/lib/languages/python";
import javascript from "highlight.js/lib/languages/javascript";
import typescript from "highlight.js/lib/languages/typescript";
import java from "highlight.js/lib/languages/java";
import cpp from "highlight.js/lib/languages/cpp";
import bash from "highlight.js/lib/languages/bash";
import jsonLang from "highlight.js/lib/languages/json";
import "highlight.js/styles/github-dark.css";

hljs.registerLanguage("python", python);
hljs.registerLanguage("javascript", javascript);
hljs.registerLanguage("js", javascript);
hljs.registerLanguage("typescript", typescript);
hljs.registerLanguage("ts", typescript);
hljs.registerLanguage("tsx", typescript);
hljs.registerLanguage("jsx", javascript);
hljs.registerLanguage("java", java);
hljs.registerLanguage("cpp", cpp);
hljs.registerLanguage("c", cpp);
hljs.registerLanguage("bash", bash);
hljs.registerLanguage("sh", bash);
hljs.registerLanguage("json", jsonLang);

interface MarkdownBodyProps {
  text: string;
}

export function MarkdownBody({ text }: MarkdownBodyProps) {
  return (
    <ReactMarkdown
      className="markdown"
      remarkPlugins={[remarkGfm]}
      components={{
        code({ className, children, inline, ...props }) {
          const match = /language-(\w+)/.exec(className || "");
          const codeText = String(children).replace(/\n$/, "");
          if (inline || !match) {
            return (
              <code className={className} {...props}>
                {children}
              </code>
            );
          }
          const lang = match[1];
          try {
            const highlighted = hljs.getLanguage(lang)
              ? hljs.highlight(codeText, { language: lang }).value
              : hljs.highlightAuto(codeText).value;
            return (
              <pre>
                <code className={`hljs ${className || ""}`} dangerouslySetInnerHTML={{ __html: highlighted }} />
              </pre>
            );
          } catch {
            return (
              <pre>
                <code className={className}>{codeText}</code>
              </pre>
            );
          }
        },
      }}
    >
      {text}
    </ReactMarkdown>
  );
}
