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
export const MOVES:Record<string,ActionFn>={
 toil:move_toil,
 haul:move_haul,
 beat:move_beat,
 tie:move_tie,
 hang:move_hang,
 trunk:move_trunk,
 wander:move_wander,
 call:move_call,
 flinch:move_flinch,
 wanderr:move_wanderr,
 wanderl:move_wanderl,
 flinchr:move_flinchr,
 flinchl:move_flinchl,
};
