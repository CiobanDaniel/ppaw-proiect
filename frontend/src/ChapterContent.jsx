import { Fragment } from 'react'

function inline(text) {
  return text.split(/(\*\*[^*\n]+\*\*|\*[^*\n]+\*)/g).map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) return <strong key={index}>{part.slice(2, -2)}</strong>
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) return <em key={index}>{part.slice(1, -1)}</em>
    return <Fragment key={index}>{part}</Fragment>
  })
}

export default function ChapterContent({ content, format }) {
  if (format !== 'markdown') return <div className="reader-content">{content}</div>
  const lines = content.split('\n')
  return <div className="formatted-content">{lines.map((line, index) => {
    const heading = /^(#{1,3})\s+(.+)$/.exec(line)
    if (heading) {
      const Tag = `h${heading[1].length + 1}`
      return <Tag key={index}>{inline(heading[2])}</Tag>
    }
    if (line.startsWith('> ')) return <blockquote key={index}>{inline(line.slice(2))}</blockquote>
    if (line.startsWith('- ')) return <p className="formatted-list-item" key={index}>• {inline(line.slice(2))}</p>
    return line ? <p key={index}>{inline(line)}</p> : <div className="formatted-space" key={index} aria-hidden="true" />
  })}</div>
}
