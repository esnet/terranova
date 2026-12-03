import { OVERRIDE_TYPES, OVERRIDE_OPERATIONS } from "../../data/constants";
import { FocusTextArea } from "./FocusTextArea.component";
import { Eye, EyeOff, Trash2, CircleHelp } from "lucide-react";
import { PktsTooltip } from "@esnet/packets-ui-react";

export function MapOverride(props: any) {
    return (
        <>
            <tr>
                <td className="controls w-24">
                    <div className="flex flew-row w-24">
                        {props.override.visible ? (
                            <Eye onClick={props.toggleVisibility} className="pkts-icon-button small-icon mr-2 py-1 h-8" />
                        ) : (
                            <EyeOff onClick={props.toggleVisibility} className="pkts-icon-button small-icon mr-2 py-1 h-8" />
                        )}
                        <Trash2 onClick={props.delete} className="pkts-icon-button small-icon py-1 h-8" />
                    </div>
                </td>
                <td className="operation pl-0">
                    <select
                        className="w-full min-w-16"
                        defaultValue={props.override.operation}
                        onChange={(e) => {
                            props.setOperation(e.target.value);
                        }}
                    >
                        {OVERRIDE_OPERATIONS.map((op) => {
                            return (
                                <option value={op.value} key={op.value}>
                                    {op.label}
                                </option>
                            );
                        })}
                    </select>
                </td>
                <td className="datatype pl-0">
                    <select
                        className="w-full min-w-[5rem]"
                        defaultValue={props.override.type}
                        onChange={(e) => {
                            props.setType(e.target.value);
                        }}
                    >
                        {OVERRIDE_TYPES.map((type) => {
                            return (
                                <option value={type.value} key={type.value}>
                                    {type.label}
                                </option>
                            );
                        })}
                    </select>
                </td>
                <td className="where text-center w-12 px-0">
                    <label className="pr-0">named</label>
                </td>
                <td className="value">
                    <div className="flex flex-row">
                        <div className="w-6/12">
                            <input
                                type="text"
                                className="mr-36"
                                value={props.override.name}
                                onChange={(e) => {
                                    props.setName(e.target.value);
                                }}
                            />
                        </div>
                        <div className="w-6/12 text-right">
                            <label className="pr-0">
                                For Dataset "
                                {props.override.datasetName || props.override.datasetId}"
                            </label>
                        </div>
                    </div>
                </td>
            </tr>
            {props.override.operation != "delete" ? (
                <tr key="override-${props.override.type}-${props.override.name}-state">
                    <td colSpan={5}>
                        <div className="flex flex-row">
                            <div className="w-4/12 text-right pl-0 pr-2">
                                <label className="pr-0">with contents:</label>
                            </div>
                            <div className="w-8/12">
                                <FocusTextArea
                                    type="text"
                                    className="w-full"
                                    value={JSON.stringify(props.override.state)}
                                    onChange={(event: any) => {
                                        props.setState(JSON.parse(event.target.value));
                                    }}
                                />
                            </div>
                        </div>
                    </td>
                </tr>
            ) : null}
            {props.override.operation != "delete" && props.override.type === "nodes" ? (
                <tr key="override-${props.override.type}-${props.override.name}-svg-source">
                    <td colSpan={5}>
                        <div className="flex flex-row">
                            <div className="w-4/12 text-right pl-0 pr-2 flex items-center justify-end gap-1">
                                <label className="pr-0">render node appearance from:</label>
                                <PktsTooltip
                                    anchor={<CircleHelp size={14} className="cursor-pointer opacity-60" />}
                                >
                                    Overrides record both a pre-rendered SVG and the template used at the time of override.
                                    This selector controls how the node appearance is determined:
                                    <br/><br/>
                                    <strong>Layer Template</strong> — always re-render using the template currently selected for the layer. Ignores any SVG stored in the override.
                                    <br/>
                                    <strong>Node Template</strong> — re-render using the template that was active when this override was created.
                                    <br/>
                                    <strong>Node SVG</strong> — use the pre-rendered SVG code stored in the override verbatim.
                                </PktsTooltip>
                            </div>
                            <div className="w-8/12">
                                <select
                                    className="w-full"
                                    value={props.override.state?.svg_source ?? "mask"}
                                    onChange={(e) => {
                                        props.setState({ ...(props.override.state || {}), svg_source: e.target.value });
                                    }}
                                >
                                    <option value="mask">Layer Template</option>
                                    <option value="svg">Node SVG</option>
                                    <option value="template">Node Template</option>
                                </select>
                            </div>
                        </div>
                    </td>
                </tr>
            ) : null}
        </>
    );
}
