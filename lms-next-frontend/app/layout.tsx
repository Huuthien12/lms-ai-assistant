import type {Metadata} from 'next';
import './style.css';
import './learning-dashboard.css';
export const metadata: Metadata={title:'DeepTutor · Học cùng học liệu Moodle',description:'Ứng dụng minh họa tích hợp Moodle'};
export default function Layout({children}:{children:React.ReactNode}) {return <html lang="vi"><body>{children}</body></html>}
