// New reenactment places (factory/runbooks/REENACT.md): one file per place, places/<name>.tsx exporting `place: SetDef`;
// register it here with ONE line `<name>:<import>,` and add library.json kit.sets.<name> + the schema enum (selftest checks all three).
import type {SetDef} from '../Kit3';
export const PLACES:Record<string,SetDef>={
};
