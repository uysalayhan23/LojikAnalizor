"""LA03 recorder. Ctrl+C requests device stop; partial files are explicitly incomplete."""
import argparse
import json
import time
from event_core import begin, read_event, Validator, event_row, PERIOD_US

def record(port, file, mode=0, channel=0, stop_requested=lambda:False):
    begin(port,mode,channel)
    file.write(json.dumps({"type":"session","version":"LA03","period_us":PERIOD_US,
                           "trigger_mode":mode,"trigger_channel":channel,"clock":"device_nominal"})+"\n")
    file.flush()
    validator=Validator()
    sent_stop=False
    while not validator.terminal:
        if stop_requested() and not sent_stop:
            if port.write(b"S")!=1:raise IOError("Incomplete stop command")
            sent_stop=True
        event=read_event(port,validator)
        file.write(json.dumps(event_row(event))+"\n")
        file.flush()
    return validator.last.kind

def main():
    import serial
    import signal
    parser=argparse.ArgumentParser()
    parser.add_argument("port")
    parser.add_argument("output")
    parser.add_argument("--mode",choices=("free","rise","fall"),default="free")
    parser.add_argument("--channel",type=int,choices=range(1,9),default=1)
    args=parser.parse_args()
    stopping=False
    def stop(*_):
        nonlocal stopping
        stopping=True
    signal.signal(signal.SIGINT,stop)
    with serial.Serial(args.port,115200,timeout=12,write_timeout=2) as port:
        time.sleep(2);port.reset_input_buffer()
        with open(args.output,"x",encoding="utf-8") as file:
            kind=record(port,file,("free","rise","fall").index(args.mode),args.channel-1,lambda:stopping)
    print("Terminal kind:",kind,"(5=loss, 6=trigger timeout, 7=time limit)")

if __name__=="__main__":
    main()
