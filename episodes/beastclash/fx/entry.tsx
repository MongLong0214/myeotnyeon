// Beast Clash extreme FX proof harness (not used by the film): XSHEET = expression sheet, IMPACT = 3 s impact beat.
import React from 'react';
import {Composition,registerRoot} from 'remotion';
import {XSheet} from './Sheet';
import {Impact} from './Impact';
registerRoot(()=><>
 <Composition id="XSHEET" component={XSheet} width={1080} height={2700} fps={30} durationInFrames={30} defaultProps={{kind:'lion' as never}}/>
 <Composition id="IMPACT" component={Impact} width={1080} height={1920} fps={30} durationInFrames={90} defaultProps={{}}/>
</>);
