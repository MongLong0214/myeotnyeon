// New reenactment actions (factory/runbooks/REENACT.md): one file per action, moves/<name>.tsx exporting `move: ActionFn`;
// register it here with ONE line `<name>:<import>,` and add library.json kit.actions.<name> (+ needs) + the schema enum.
import type {ActionFn} from '../Kit3';
export const MOVES:Record<string,ActionFn>={
};
