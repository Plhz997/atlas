import SourceViewer from '../../source-viewer';
export default async function SourcePage({params}:{params:Promise<{id:string}>}){
 const {id}=await params;return <SourceViewer id={id}/>;
}
