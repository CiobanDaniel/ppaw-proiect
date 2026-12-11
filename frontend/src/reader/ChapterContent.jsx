import { Fragment } from 'react'
import { useText } from '../languageContext'

function inline(text) {
  return text.split(/(\*\*[^*\n]+\*\*|\*[^*\n]+\*)/g).map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) return <strong key={index}>{part.slice(2, -2)}</strong>
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) return <em key={index}>{part.slice(1, -1)}</em>
    return <Fragment key={index}>{part}</Fragment>
  })
}

function renderImage(image, key) {
  const url = image.sursa === 'revizie' ? `/api/studio/revizie-imagini/${image.id}` : `/api/imagini/${image.id}`
  return <figure key={key}><img className="chapter-image" src={url} alt={image.text_alternativ} /></figure>
}

export default function ChapterContent({ content, format, images = [] }) {
  const text = useText()
  if (format !== 'markdown') return <><div className="reader-content">{content}</div>{images.map((image) => renderImage(image, `${image.sursa || 'public'}-${image.id}`))}</>
  const lines = content.split('\n')
  const imageMap = new Map(images.map((image) => [`${image.sursa === 'revizie' ? 'r' : 'p'}:${image.id}`, image]))
  const reference = (line) => {
    const match = /^\[(imagine|imagine-noua):([1-9][0-9]{0,9})\][ \t\r]*$/.exec(line)
    return match ? `${match[1] === 'imagine' ? 'p' : 'r'}:${match[2]}` : null
  }
  const referenced = new Set(lines.map(reference).filter(Boolean))
  return <div className="formatted-content">{lines.map((line, index) => {
    const imageRef = reference(line)
    if (imageRef) {
      const image = imageMap.get(imageRef)
      return image ? renderImage(image, `inline-${index}`) : <p key={index}>{text('Imagine indisponibilă.', 'Image unavailable.')}</p>
    }
    const heading = /^(#{1,3})\s+(.+)$/.exec(line)
    if (heading) {
      const Tag = `h${heading[1].length + 1}`
      return <Tag key={index}>{inline(heading[2])}</Tag>
    }
    if (line.startsWith('> ')) return <blockquote key={index}>{inline(line.slice(2))}</blockquote>
    if (line.startsWith('- ')) return <p className="formatted-list-item" key={index}>• {inline(line.slice(2))}</p>
    return line ? <p key={index}>{inline(line)}</p> : <div className="formatted-space" key={index} aria-hidden="true" />
  })}{images.filter((image) => !referenced.has(`${image.sursa === 'revizie' ? 'r' : 'p'}:${image.id}`)).map((image) => renderImage(image, `remaining-${image.sursa || 'public'}-${image.id}`))}</div>
}
