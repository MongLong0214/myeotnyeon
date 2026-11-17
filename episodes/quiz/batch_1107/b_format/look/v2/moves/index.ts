// New reenactment actions (factory/runbooks/REENACT.md): one file per action, moves/<name>.tsx exporting `move: ActionFn`;
// register it here with ONE line `<name>:<import>,` and add library.json kit.actions.<name> (+ needs) + the schema enum.
import type {ActionFn} from '../Kit3';
import {move as move_toil} from './toil';
import {move as move_haul} from './haul';
import {move as move_beat} from './beat';
import {move as move_tie} from './tie';
import {move as move_hang} from './hang';
import {move as move_trunk} from './trunk';
import {move as move_wander} from './wander';
import {move as move_call} from './call';
import {move as move_flinch} from './flinch';
import {move as move_flinchl} from './flinchl';
import {move as move_flinchr} from './flinchr';
import {move as move_wanderl} from './wanderl';
import {move as move_wanderr} from './wanderr';
import {move as move_windowin} from './windowin';
import {move as move_ignore} from './ignore';
import {move as move_drag} from './drag';
import {move as move_cruisex} from './cruisex';
import {move as move_armcut} from './armcut';
import {move as move_frontview} from './frontview';
import {move as move_lowwheel} from './lowwheel';
import {move as move_distant} from './distant';
import {move as move_overhead} from './overhead';
import {move as move_rearview} from './rearview';
import {move as move_sitclutch} from './sitclutch';
import {move as move_fling} from './fling';
import {move as move_tumblelow} from './tumblelow';
import {move as move_kneehit} from './kneehit';
import {move as move_taillights} from './taillights';
import {move as move_painface} from './painface';
import {move as move_threat} from './threat';
import {move as move_forklift} from './forklift';
import {move as move_forkload} from './forkload';
import {move as move_pickupfast} from './pickupfast';
export const MOVES:Record<string,ActionFn>={
 toil:move_toil,
 haul:move_haul,
 beat:move_beat,
 tie:move_tie,
 hang:move_hang,
 trunk:move_trunk,
 wander:move_wander,
 call:move_call,
 drag:move_drag,
 fling:move_fling,
 tumblelow:move_tumblelow,
 kneehit:move_kneehit,
 taillights:move_taillights,
 painface:move_painface,
 threat:move_threat,
 forklift:move_forklift,
 forkload:move_forkload,
 pickupfast:move_pickupfast,
 armcut:move_armcut,
 frontview:move_frontview,
 lowwheel:move_lowwheel,
 distant:move_distant,
 overhead:move_overhead,
 rearview:move_rearview,
 sitclutch:move_sitclutch,
 cruisex:move_cruisex,
 ignore:move_ignore,
 windowin:move_windowin,
 flinch:move_flinch,
 wanderr:move_wanderr,
 wanderl:move_wanderl,
 flinchr:move_flinchr,
 flinchl:move_flinchl,
};
