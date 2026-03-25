import ReactMarkdown from "react-markdown";

type Props = {
  text: string;
};

/**
 * Renders agent markdown safely (no raw HTML — default react-markdown behavior).
 */
export function MarkdownOutput({ text }: Props) {
  const src = text?.trim() ? text : "—";
  return (
    <div className="agent-output-markdown markdown-body">
      <ReactMarkdown>{src}</ReactMarkdown>
    </div>
  );
}
