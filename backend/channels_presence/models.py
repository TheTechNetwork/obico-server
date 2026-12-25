from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils.timezone import now

from channels_presence.signals import presence_changed
from lib.websockets.groups import group_add, group_discard


class PresenceManager(models.Manager):
    def touch(self, channel_name):
        presences = self.filter(channel_name=channel_name)
        presences.update(last_seen=now())
        # Redis forgets a group's member a day after it was added. A printer can
        # stay connected for longer than that.
        for group in presences.values_list('room__channel_name', flat=True):
            group_add(group, channel_name)


class Presence(models.Model):
    room = models.ForeignKey('Room', on_delete=models.CASCADE)
    channel_name = models.CharField(
        max_length=255, help_text='Reply channel for connection that is present'
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.CASCADE)
    last_seen = models.DateTimeField(default=now)

    objects = PresenceManager()

    class Meta:
        unique_together = [('room', 'channel_name')]

    def __str__(self):
        return self.channel_name


class RoomManager(models.Manager):
    def add(self, room_channel_name, user_channel_name, user=None):
        room, _ = self.get_or_create(channel_name=room_channel_name)
        room.add_presence(user_channel_name, user)
        return room

    def remove(self, room_channel_name, user_channel_name):
        room = self.filter(channel_name=room_channel_name).first()
        if room:
            room.remove_presence(user_channel_name)

    def prune_presences(self, age):
        for room in self.all():
            room.prune_presences(age)

    def prune_rooms(self):
        self.filter(presence__isnull=True).delete()


class Room(models.Model):
    channel_name = models.CharField(
        max_length=255, unique=True, help_text='Group channel name for this room'
    )

    objects = RoomManager()

    def __str__(self):
        return self.channel_name

    def add_presence(self, channel_name, user=None):
        presence, created = Presence.objects.get_or_create(
            room=self,
            channel_name=channel_name,
            user=user if user and user.is_authenticated else None,
        )
        if created:
            group_add(self.channel_name, channel_name)
            self.broadcast_changed(added=presence)

    def remove_presence(self, channel_name):
        presence = Presence.objects.filter(room=self, channel_name=channel_name).first()
        if presence is None:
            return
        group_discard(self.channel_name, channel_name)
        presence.delete()
        self.broadcast_changed(removed=presence)

    def prune_presences(self, age):
        deleted, _ = Presence.objects.filter(
            room=self, last_seen__lt=now() - timedelta(seconds=age)
        ).delete()
        if deleted:
            self.broadcast_changed(bulk_change=True)

    def get_anonymous_count(self):
        return self.presence_set.filter(user=None).count()

    def broadcast_changed(self, added=None, removed=None, bulk_change=False):
        presence_changed.send(
            sender=self.__class__,
            room=self,
            added=added,
            removed=removed,
            bulk_change=bulk_change,
        )
