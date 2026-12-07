import { Fragment } from 'react'

function inline(text) {
  return text.split(/(\*\*[^*\n]+\*\*|\*[^*\n]+\*)/g).map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) return <strong key={index}>{part.slice(2, -2)}</strong>
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) return <em key={index}>{part.slice(1, -1)}</em>
    return <Fragment key={index}>{part}</Fragment>
  })
}

function renderImage(image, key) {
  return <figure key={key}><img className="chapter-image" src={`/api/imagini/${image.id}`} alt={image.text_alternativ} /></figure>
}

export default function ChapterContent({ content, format, images = [] }) {
  if (format !== 'markdown') return <><div className="reader-content">{content}</div>{images.map((image) => renderImage(image, image.id))}</>
  const lines = content.split('\n')
  const imageMap = new Map(images.map((image) => [String(image.id), image]))
  const referenced = new Set(lines.map((line) => /^\[imagine:([1-9][0-9]{0,9})\][ \t\r]*$/.exec(line)?.[1]).filter(Boolean))
  return <div className="formatted-content">{lines.map((line, index) => {
    const imageRef = /^\[imagine:([1-9][0-9]{0,9})\][ \t\r]*$/.exec(line)
    if (imageRef) {
      const image = imageMap.get(imageRef[1])
      return image ? renderImage(image, `inline-${index}`) : <p key={index}>Imagine indisponibilă.</p>
    }
    const heading = /^(#{1,3})\s+(.+)$/.exec(line)
    if (heading) {
      const Tag = `h${heading[1].length + 1}`
      return <Tag key={index}>{inline(heading[2])}</Tag>
    }
    if (line.startsWith('> ')) return <blockquote key={index}>{inline(line.slice(2))}</blockquote>
    if (line.startsWith('- ')) return <p className="formatted-list-item" key={index}>• {inline(line.slice(2))}</p>
    return line ? <p key={index}>{inline(line)}</p> : <div className="formatted-space" key={index} aria-hidden="true" />
  })}{images.filter((image) => !referenced.has(String(image.id))).map((image) => renderImage(image, `remaining-${image.id}`))}</div>
}
