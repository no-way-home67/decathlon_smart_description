import { useEffect, useRef } from 'react';
import { DATA } from './data';

export default function Details({ name }) {
  const sheet = useRef(null);

  useEffect(() => {
    window.scrollTo(0, 0);
    const io = new IntersectionObserver(
      (es) => es.forEach((e) => e.target.classList.toggle('in', e.isIntersecting)),
      { threshold: 0.15 }
    );
    sheet.current?.querySelectorAll('.rv').forEach((e) => io.observe(e));
    const onScroll = () => document.body.classList.toggle('down', !!name && window.scrollY > window.innerHeight * 0.2);
    window.addEventListener('scroll', onScroll);
    return () => {
      io.disconnect();
      window.removeEventListener('scroll', onScroll);
      document.body.classList.remove('down');
      window.scrollTo(0, 0);
    };
  }, [name]);

  if (!name) return null;
  const [long, specs] = DATA[name];

  return (
    <div id="more">
      <div className="space" />
      <div className="sheet" ref={sheet} key={name}>
        <div className="rv">
          <h2>{name}</h2>
          <p>{long}</p>
          <div className="specs">{specs.map((s) => <span key={s}>{s}</span>)}</div>
        </div>
      </div>
    </div>
  );
}
