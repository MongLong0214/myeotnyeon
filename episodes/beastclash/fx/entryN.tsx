import React from 'react';
import {Composition,registerRoot} from 'remotion';
import {XSheet} from './SheetN';
registerRoot(()=><>
 <Composition id="XSHEET" component={XSheet} width={1080} height={2700} fps={30} durationInFrames={30} defaultProps={{kind:'lion' as never}}/>
</>);
