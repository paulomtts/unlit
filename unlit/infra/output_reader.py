import os
import select
import stat


def reader_gone(descriptor: int) -> bool:
    """Whether `descriptor` is a pipe or a socket that nobody can read from any more; nothing is written or waited for.

    A pipe is gone once every read end is closed, a socket once its peer is closed; a peer that only stopped writing is
    still there. Any other kind of descriptor (a file, a terminal, a device) and one that cannot be examined are never
    gone.
    """
    try:
        mode = os.fstat(descriptor).st_mode
    except OSError:
        return False
    if not (stat.S_ISFIFO(mode) or stat.S_ISSOCK(mode)):
        return False
    poller = select.poll()
    poller.register(descriptor, 0)
    return any(events & (select.POLLERR | select.POLLHUP) for _, events in poller.poll(0))
